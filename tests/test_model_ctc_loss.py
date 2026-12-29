"""Check the native SenseVoiceSmall CTC training objective without a checkpoint."""
import unittest
from importlib.util import find_spec

import torch


@unittest.skipUnless(find_spec("funasr"), "the model requires FunASR")
class CtcLossTest(unittest.TestCase):
    """Compare the loss and gradients with the only valid paths in a tiny batch."""

    def test_repeated_label_uses_the_configured_blank(self):
        from model import SenseVoiceSmall

        for blank, label in [(0, 3), (3, 0)]:
            with self.subTest(blank=blank):
                model = SenseVoiceSmall(
                    encoder="SenseVoiceEncoderSmall", input_size=4, vocab_size=4, blank_id=blank,
                    encoder_conf=dict(output_size=4, attention_heads=1, num_blocks=1, linear_units=8),
                )
                with torch.no_grad():
                    model.ctc.ctc_lo.weight.copy_(torch.eye(4))
                    model.ctc.ctc_lo.bias.zero_()

                # Repeating 1 in three frames requires a blank in the middle.
                # The shorter item has no room for blanks. Its last frame is padding.
                logits = torch.tensor([
                    [[0., 4., 0., 0.], [0., 0., 0., 4.], [0., 4., 0., 0.]],
                    [[2., 0., 0., 0.], [0., 0., 2., 0.], [0., 0., 0., 4.]],
                ], requires_grad=True)
                loss, _ = model._calc_ctc_loss(
                    logits, torch.tensor([3, 2]), torch.tensor([[1, 1], [label, 2]]), torch.tensor([2, 2])
                )
                log_probs = logits.log_softmax(-1)
                first = log_probs[0, [0, 1, 2], [1, blank, 1]].sum()
                second = log_probs[1, [0, 1], [label, 2]].sum()
                expected = -(first + second) / 2
                torch.testing.assert_close(loss, expected)
                actual_grad, = torch.autograd.grad(loss, logits)
                expected_grad, = torch.autograd.grad(expected, logits)
                torch.testing.assert_close(actual_grad, expected_grad)


if __name__ == "__main__":
    unittest.main()
