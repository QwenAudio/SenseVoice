"""Exercise short last chunks with the actual CPU filterbank."""

import numpy as np
import pytest

pytest.importorskip("kaldi_native_fbank")
from utils.frontend import WavFrontend, WavFrontendOnline


OPTIONS = dict(lfr_m=7, lfr_n=6, dither=0.0)


def _stream(frontend, audio, final):
    return frontend.extract_fbank(audio[None, :], np.array([audio.size]), is_final=final)


@pytest.mark.parametrize("samples", [400, 560, 879, 880, 1200, 1600])
def test_final_chunk_matches_separate_flush_and_offline_features(samples):
    audio = np.linspace(-0.1, 0.1, samples, dtype=np.float32)
    offline = WavFrontend(**OPTIONS)
    expected, _ = offline.lfr_cmvn(offline.fbank(audio)[0])

    for parts in ([audio], [audio, audio[:0]], [audio[:400], audio[400:]]):
        frontend = WavFrontendOnline(**OPTIONS)
        emitted = []
        for index, part in enumerate(parts):
            features, lengths = _stream(frontend, part, index == len(parts) - 1)
            if features.size:
                assert lengths.tolist() == [features.shape[1]]
                emitted.append(features[0])
            else:
                assert not lengths.any()
        assert emitted
        np.testing.assert_array_equal(np.concatenate(emitted), expected)
        assert frontend.input_cache is None
        assert frontend.lfr_splice_cache == []
        assert frontend.reserve_waveforms is None


@pytest.mark.parametrize("samples", [0, 1, 399])
def test_final_audio_shorter_than_one_frame_does_not_leak_into_next_stream(samples):
    frontend = WavFrontendOnline(**OPTIONS)
    features, lengths = _stream(frontend, np.ones(samples, dtype=np.float32), True)
    assert features.size == 0
    assert not lengths.any()

    audio = np.zeros(1600, dtype=np.float32)
    actual, _ = _stream(frontend, audio, True)
    expected, _ = _stream(WavFrontendOnline(**OPTIONS), audio, True)
    np.testing.assert_array_equal(actual, expected)
