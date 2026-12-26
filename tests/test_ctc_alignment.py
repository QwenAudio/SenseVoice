import unittest

import torch

from utils.ctc_alignment import ctc_forced_align


# Five frames of a two-label utterance. A sixth blank frame sits past the
# length and must not move the alignment.
_FRAMES = [
    [-1.99, -1.09, -2.18, -1.83, -1.36],
    [-0.29, -4.06, -4.18, -3.26, -1.72],
    [-0.93, -1.8, -2.21, -2.37, -1.44],
    [-4.04, -4.09, -2.9, -2.12, -0.23],
    [-3.59, -3.29, -0.24, -2.61, -2.63],
]


class CtcAlignmentTests(unittest.TestCase):
    def test_large_labels_and_state_indices_are_not_truncated(self):
        targets = torch.tensor([[300, 301] * 70])
        frames = targets.size(1)
        emissions = torch.full((1, frames, 302), -10.0)
        emissions[0, torch.arange(frames), targets[0]] = 0
        lengths = torch.tensor([frames])
        aligned = ctc_forced_align(emissions, targets, lengths, lengths)
        self.assertEqual(aligned.dtype, targets.dtype)
        self.assertTrue(torch.equal(aligned, targets))

    def test_frames_past_the_length_do_not_move_the_alignment(self):
        frames = torch.tensor(_FRAMES)
        extra = torch.tensor([[0.0, -8.0, -8.0, -8.0, -8.0]])
        emissions = torch.cat([frames, extra], dim=0).unsqueeze(0)
        targets = torch.tensor([[1, 1]])
        aligned = ctc_forced_align(emissions, targets, torch.tensor([5]), torch.tensor([2]))
        self.assertEqual(aligned[0, :5].tolist(), [1, 0, 0, 0, 1])

    def test_full_length_alignment_stays(self):
        emissions = torch.tensor(_FRAMES).unsqueeze(0)
        aligned = ctc_forced_align(emissions, torch.tensor([[1, 1]]), torch.tensor([5]), torch.tensor([2]))
        self.assertEqual(aligned[0].tolist(), [1, 0, 0, 0, 1])

    def test_ignore_id_does_not_change_the_targets(self):
        targets = torch.tensor([[1, -1]])
        emissions = torch.zeros(1, 3, 4)
        ctc_forced_align(emissions, targets, torch.tensor([3]), torch.tensor([2]))
        self.assertEqual(targets.tolist(), [[1, -1]])

    def test_an_unequal_length_batch_matches_each_item_cropped(self):
        frames = torch.tensor(_FRAMES)
        extra = torch.tensor([[0.0, -8.0, -8.0, -8.0, -8.0]])
        padded = torch.cat([frames, extra])
        emissions = torch.stack([padded, padded])
        targets = torch.tensor([[1, 1], [1, 1]])
        input_lengths = torch.tensor([5, 6])
        target_lengths = torch.tensor([2, 2])
        batched = ctc_forced_align(emissions, targets, input_lengths, target_lengths)
        for i, length in enumerate(input_lengths.tolist()):
            single = ctc_forced_align(
                emissions[i : i + 1, :length], targets[i : i + 1], torch.tensor([length]), target_lengths[i : i + 1]
            )
            self.assertEqual(batched[i, :length].tolist(), single[0].tolist())

    def test_lengths_on_the_cpu_work_with_emissions_on_an_accelerator(self):
        if torch.cuda.is_available():
            device = torch.device("cuda")
        elif torch.backends.mps.is_available():
            device = torch.device("mps")
        else:
            self.skipTest("needs an accelerator")
        torch.manual_seed(0)
        emissions = torch.randn(2, 7, 5).log_softmax(-1)
        targets = torch.tensor([[1, 2], [2, 1]])
        input_lengths = torch.tensor([7, 5])
        target_lengths = torch.tensor([2, 2])
        expected = ctc_forced_align(emissions, targets, input_lengths, target_lengths)
        aligned = ctc_forced_align(
            emissions.to(device), targets.to(device), input_lengths, target_lengths.to(device)
        )
        self.assertEqual(aligned.cpu()[0].tolist(), expected[0].tolist())
        self.assertEqual(aligned.cpu()[1, :5].tolist(), expected[1, :5].tolist())

    def test_cpu_targets_and_target_lengths_work_with_accelerator_emissions(self):
        if torch.cuda.is_available():
            device = torch.device("cuda")
        elif torch.backends.mps.is_available():
            device = torch.device("mps")
        else:
            self.skipTest("needs an accelerator")
        torch.manual_seed(0)
        emissions = torch.randn(2, 7, 5).log_softmax(-1)
        targets = torch.tensor([[1, 2], [2, 1]])
        input_lengths = torch.tensor([7, 5])
        target_lengths = torch.tensor([2, 2])
        expected = ctc_forced_align(emissions, targets, input_lengths, target_lengths)
        aligned = ctc_forced_align(emissions.to(device), targets, input_lengths, target_lengths)
        self.assertEqual(aligned.device.type, device.type)
        self.assertEqual(aligned.cpu()[0].tolist(), expected[0].tolist())
        self.assertEqual(aligned.cpu()[1, :5].tolist(), expected[1, :5].tolist())

    def test_padding_outside_target_lengths_is_not_a_label(self):
        emissions = torch.tensor(_FRAMES).expand(3, -1, -1)
        targets = torch.tensor([[1, 2], [2, -100], [99, 99]], dtype=torch.int32)
        original = targets.clone()
        lengths = torch.tensor([2, 1, 0])
        actual = ctc_forced_align(emissions, targets, torch.tensor([5, 5, 5]), lengths, blank=4)

        for i, length in enumerate(lengths.tolist()):
            expected = ctc_forced_align(
                emissions[i:i + 1], targets[i:i + 1, :length], torch.tensor([5]), lengths[i:i + 1], blank=4
            )
            self.assertTrue(torch.equal(actual[i], expected[0]))
        self.assertEqual(actual.dtype, targets.dtype)
        self.assertTrue(torch.equal(targets, original))

    def test_empty_targets_align_to_blanks(self):
        emissions = torch.tensor(_FRAMES).unsqueeze(0)
        targets = torch.empty((1, 0), dtype=torch.long)
        aligned = ctc_forced_align(emissions, targets, torch.tensor([5]), torch.tensor([0]))
        self.assertEqual(aligned.tolist(), [[0, 0, 0, 0, 0]])

    def test_scalar_input_length_applies_to_the_entire_batch(self):
        frames = torch.tensor(_FRAMES)
        emissions = torch.stack([frames, frames])
        targets = torch.tensor([[1, 1], [1, 1]])
        lengths = torch.tensor([2, 2])
        expected = ctc_forced_align(emissions, targets, torch.tensor([5, 5]), lengths)
        aligned = ctc_forced_align(emissions, targets, torch.tensor(5), lengths)
        self.assertTrue(torch.equal(aligned, expected))

    def test_scalar_target_length_still_scores_each_items_end_state(self):
        emissions = torch.zeros(2, 4, 3)
        emissions[0, :, 1] = 10
        emissions[1, 0, 2] = 10
        emissions[1, 1:, 0] = 10
        targets = torch.tensor([[1], [2]])
        aligned = ctc_forced_align(emissions, targets, torch.tensor([4, 4]), torch.tensor(1))
        self.assertEqual(aligned.tolist(), [[1, 1, 1, 1], [2, 0, 0, 0]])

    def test_zero_frame_emissions_return_empty_alignment(self):
        emissions = torch.empty((2, 0, 5))
        targets = torch.tensor([[1, 2], [2, 1]])
        aligned = ctc_forced_align(emissions, targets, torch.tensor([0, 0]), torch.tensor([2, 2]))
        self.assertEqual(tuple(aligned.shape), (2, 0))
        self.assertEqual(aligned.dtype, targets.dtype)

    def test_zero_input_length_item_in_batch_stays_blank(self):
        frames = torch.tensor(_FRAMES)
        emissions = torch.stack([frames, frames])
        targets = torch.tensor([[1, 1], [1, 1]])
        aligned = ctc_forced_align(emissions, targets, torch.tensor([5, 0]), torch.tensor([2, 1]))
        self.assertEqual(aligned[0].tolist(), [1, 0, 0, 0, 1])
        self.assertEqual(aligned[1].tolist(), [0, 0, 0, 0, 0])


if __name__ == "__main__":
    unittest.main()
