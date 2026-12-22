"""Check CMVN loading in the stand-alone SenseVoice frontends."""

import numpy as np
import pytest

pytest.importorskip("kaldi_native_fbank")
from utils.frontend import WavFrontend, WavFrontendOnline


CMVN = "<AddShift> 2 2\n<LearnRateCoef> 1 [ 1 -2 ]\n<Rescale> 2 2\n<LearnRateCoef> 1 [ 0.5 2 ]\n"


@pytest.mark.parametrize("frontend", [WavFrontend, WavFrontendOnline])
def test_blank_lines_preserve_cmvn_and_features(frontend, tmp_path):
    path = tmp_path / "am.mvn"
    path.write_text("\n" + CMVN.replace("\n", "\n \t\n"), encoding="utf-8")
    reader = frontend(cmvn_file=str(path))

    assert reader.cmvn.dtype == np.float64
    np.testing.assert_array_equal(reader.cmvn, [[1, -2], [0.5, 2]])
    features = np.array([[0, 2], [-2, 4]], dtype=np.float32)
    np.testing.assert_array_equal(reader.apply_cmvn(features), [[0.5, 0], [-0.5, 4]])


@pytest.mark.parametrize(
    "content",
    ["", " \t\n", "<AddShift> 2 2\n", CMVN.split("<Rescale>")[0] + "<Rescale>\n", CMVN.replace("\n", " ")],
    ids=["empty", "blank", "missing-shift", "missing-rescale", "compact"],
)
def test_missing_statistics_fail_at_load_time(tmp_path, content):
    path = tmp_path / "bad.mvn"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError) as error:
        WavFrontend(cmvn_file=str(path))
    assert str(path) in str(error.value)
