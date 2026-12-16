import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("bash"), "finetune.sh requires Bash")
class FinetuneLauncherTest(unittest.TestCase):
    """Capture the launch arguments without training or accessing GPUs."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="sensevoice test ")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.data = self.root / "data"
        self.data.mkdir()
        self.train = self.data / "train.jsonl"
        self.val = self.data / "val.jsonl"
        for path in (self.train, self.val):
            path.write_text('{}\n')
        self.tool = self.bin / "funasr-train-ds"
        self.tool.touch(mode=0o755)
        stub = self.bin / "torchrun"
        stub.write_text('#!/bin/bash\nprintf "%s\\n" "$CUDA_VISIBLE_DEVICES" "$@" > args\n')
        stub.chmod(0o755)

    def launch(self, **env: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["bash", str(ROOT / "finetune.sh")],
            cwd=self.root,
            env={"PATH": f"{self.bin}:{os.defpath}", **env},
            timeout=10,
            capture_output=True,
            text=True,
        )

    def test_default_entry_point_and_two_gpus(self):
        result = self.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        args = (self.root / "args").read_text().splitlines()
        self.assertEqual(args[0], "0,1")
        self.assertEqual(args[args.index("--nproc_per_node") + 1], "2")
        self.assertIn(str(self.tool), args)
        self.assertIn(f'++train_data_set_list="{self.train}"', args)
        self.assertIn(f'++valid_data_set_list="{self.val}"', args)
        self.assertIn(f'++train_conf.deepspeed_config="{self.root}/deepspeed_conf/ds_stage1.json"', args)

    def test_overrides_with_spaces(self):
        train = self.train.rename(self.data / "training set.jsonl")
        val = self.val.rename(self.data / "held out.jsonl")
        trainer = self.root / "custom trainer.py"
        trainer.touch()
        result = self.launch(
            TRAIN_DATA=str(train), VAL_DATA=str(val), TRAIN_TOOL=str(trainer),
            CUDA_VISIBLE_DEVICES="3", WORLD_SIZE="2", RANK="1",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        args = (self.root / "args").read_text().splitlines()
        self.assertEqual(args[0], "3")
        for flag, value in [("--nproc_per_node", "1"), ("--nnodes", "2"), ("--node_rank", "1")]:
            self.assertEqual(args[args.index(flag) + 1], value)
        self.assertIn(str(trainer), args)
        self.assertIn(f'++train_data_set_list="{train}"', args)
        self.assertIn(f'++valid_data_set_list="{val}"', args)

    def test_hydra_receives_quoted_string_paths(self):
        train = self.train.rename(self.data / '训练集 (一期).jsonl')
        val = self.val.rename(self.data / '評価 "A,B".jsonl')
        result = self.launch(TRAIN_DATA=str(train), VAL_DATA=str(val))
        self.assertEqual(result.returncode, 0, result.stderr)
        args = (self.root / "args").read_text().splitlines()
        self.assertIn(f'++train_data_set_list="{train}"', args)
        self.assertIn(f'++valid_data_set_list="{self.data}/評価 \\"A,B\\".jsonl"', args)

    def test_legacy_train_script_next_to_funasr(self):
        self.tool.rename(self.bin / "funasr")
        path = self.bin / "train_ds.py"
        path.touch()
        result = self.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(str(path), (self.root / "args").read_text().splitlines())

    def test_invalid_inputs_do_not_start_training(self):
        other = self.root / "empty.jsonl"
        other.touch()
        cases = [
            {"TRAIN_DATA": str(self.root / "missing")},
            {"VAL_DATA": str(other)},
            {"VAL_DATA": str(self.train)},
            {"TRAIN_TOOL": str(self.root / "missing.py")},
        ]
        for env in cases:
            with self.subTest(env=env):
                result = self.launch(**env)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(next(iter(env)), result.stderr)
                self.assertFalse((self.root / "args").exists())
                self.assertFalse((self.root / "outputs").exists())

    def test_invalid_device_list_does_not_launch_workers(self):
        for value in ("", "-1", "cpu", "1,", ",0", "1,,2", "1,1", "0;echo test"):
            with self.subTest(value=value):
                result = self.launch(CUDA_VISIBLE_DEVICES=value)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("CUDA_VISIBLE_DEVICES", result.stderr)
                self.assertFalse((self.root / "args").exists())
                self.assertFalse((self.root / "outputs").exists())

    def test_visible_device_ids_are_preserved(self):
        for value in ("3,7", "GPU-01234567,GPU-abcd1234", "MIG-abcdef12", "MIG-GPU-abcd1234/1/0"):
            with self.subTest(value=value):
                result = self.launch(CUDA_VISIBLE_DEVICES=value)
                self.assertEqual(result.returncode, 0, result.stderr)
                args = (self.root / "args").read_text().splitlines()
                self.assertEqual(args[0], value)
                self.assertEqual(int(args[args.index("--nproc_per_node") + 1]), len(value.split(",")))

    def test_missing_manifests_do_not_fall_back_to_examples(self):
        self.train.rename(self.data / "train_example.jsonl")
        self.val.rename(self.data / "val_example.jsonl")
        result = self.launch()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(str(self.train), result.stderr)
        self.assertFalse((self.root / "args").exists())
