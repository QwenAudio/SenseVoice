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
def test_offline_audio_shorter_than_one_frame_has_empty_lfr_features(samples):
    frontend = WavFrontend(**OPTIONS)
    features, _ = frontend.fbank(np.zeros(samples, dtype=np.float32))
    stacked, length = frontend.lfr_cmvn(features)
    assert stacked.shape == (0, OPTIONS["lfr_m"] * features.shape[1])
    assert stacked.dtype == np.float32
    assert length == 0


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


@pytest.mark.parametrize("split", [0, 399, 560, 1599, 3200])
def test_padding_never_supplies_frames_or_enters_the_stream_cache(split):
    audio = np.linspace(-0.1, 0.1, 3200, dtype=np.float32)
    offline = WavFrontend(**OPTIONS)
    expected, _ = offline.lfr_cmvn(offline.fbank(audio)[0])

    frontend = WavFrontendOnline(**OPTIONS)
    emitted = []
    for part, final in [(audio[:split], False), (audio[split:], True)]:
        packet = np.pad(part, (0, 3200 - part.size), constant_values=0.5)
        features, lengths = frontend.extract_fbank(
            packet[None, :], np.array([part.size], dtype=np.int32), is_final=final
        )
        if features.size:
            assert lengths.tolist() == [features.shape[1]]
            emitted.append(features[0])

    np.testing.assert_array_equal(np.concatenate(emitted), expected)


def test_empty_padded_flush_only_emits_pending_frames():
    frontend = WavFrontendOnline(**OPTIONS)
    audio = np.ones(400, dtype=np.float32)
    features, _ = _stream(frontend, audio, False)
    assert features.size == 0

    actual, lengths = frontend.extract_fbank(
        np.zeros((1, 3200), dtype=np.float32), np.array([0]), is_final=True
    )
    expected, _ = _stream(WavFrontendOnline(**OPTIONS), audio, True)
    assert lengths.tolist() == [1]
    np.testing.assert_array_equal(actual, expected)


@pytest.mark.parametrize("length", [-1, 401, 2.5])
def test_invalid_packet_length_does_not_change_cached_samples(length):
    frontend = WavFrontendOnline(**OPTIONS)
    audio = np.linspace(-0.1, 0.1, 400, dtype=np.float32)
    _stream(frontend, audio[:300], False)

    with pytest.raises(ValueError, match="input_lengths"):
        frontend.extract_fbank(audio[None, :], np.array([length]))

    actual, _ = _stream(frontend, audio[300:], True)
    expected, _ = _stream(WavFrontendOnline(**OPTIONS), audio, True)
    np.testing.assert_array_equal(actual, expected)
