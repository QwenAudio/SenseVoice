"""Exercise the export demo's ONNX batching and CTC decoding without model weights."""

from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

for package in ("torch", "librosa", "jieba", "kaldi_native_fbank", "onnxruntime"):
    pytest.importorskip(package)
from utils.model_bin import SenseVoiceSmallONNX


def make_model():
    model = SenseVoiceSmallONNX.__new__(SenseVoiceSmallONNX)
    model.batch_size = 2
    model.blank_id = 0
    model.frontend = SimpleNamespace(opts=SimpleNamespace(frame_opts=SimpleNamespace(samp_freq=16000)))
    model.load_data = lambda rows, fs: rows
    model.extract_feat = lambda rows: (np.array(rows), np.array(rows, dtype=np.int32))

    def infer(rows, lengths, language, textnorm):
        # Token 9 is padding. Repeated labels separated by a blank should survive.
        tokens = [[row, row, 0, row, 9] for row in rows]
        return np.eye(10, dtype=np.float32)[tokens], np.array([4, 2][:len(rows)])

    model.infer = Mock(side_effect=infer)
    return model


def test_all_rows_use_their_own_ctc_length():
    model = make_model()
    result = model([1, 2, 3], [0], [15])
    assert result == [[1, 1], [2], [3, 3]]
    tokenizer = SimpleNamespace(tokens2text=lambda ids: "".join(map(str, ids)))
    assert model([1, 2, 3], [0], [15], tokenizer=tokenizer) == ["11", "2", "33"]


@pytest.mark.parametrize("language,textnorm", [
    ([3, 4, 11], [15]),
    ([0], [14, 15, 14]),
    ([3, 4, 11], [14, 15, 14]),
])
def test_query_rows_follow_the_current_batch(language, textnorm):
    model = make_model()
    model([1, 2, 3], language, textnorm)
    assert model.infer.call_count == 2
    for start, call in zip((0, 2), model.infer.call_args_list):
        for tags, sent in zip((language, textnorm), call.args[2:]):
            assert sent.dtype == np.int32
            expected = tags * 3 if len(tags) == 1 else tags
            assert sent.tolist() == expected[start:start + 2]


@pytest.mark.parametrize("name", ["language", "textnorm"])
def test_wrong_query_count_fails_before_inference(name):
    model = make_model()
    tags = {"language": [0], "textnorm": [15]}
    tags[name] *= 2
    with pytest.raises(ValueError, match=name):
        model([1, 2, 3], **tags)
    model.infer.assert_not_called()
