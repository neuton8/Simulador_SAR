import numpy as np
import pytest

from sar_sim.render.colormaps import VIRIDIS, lut_from_hex


class TestViridis:
    def test_shape_and_dtype(self):
        assert VIRIDIS.shape == (256, 3)
        assert VIRIDIS.dtype == np.uint8

    def test_known_colours(self):
        np.testing.assert_array_equal(VIRIDIS[0], [68, 1, 84])
        np.testing.assert_array_equal(VIRIDIS[128], [33, 145, 140])
        np.testing.assert_array_equal(VIRIDIS[255], [253, 231, 37])


class TestLutFromHex:
    def test_rows_alternate(self):
        lut = lut_from_hex("000000ffffff" * 128)
        np.testing.assert_array_equal(lut[0::2], np.zeros((128, 3)))
        np.testing.assert_array_equal(lut[1::2], np.full((128, 3), 255))

    def test_validation(self):
        with pytest.raises(ValueError, match="256 colours"):
            lut_from_hex("abc")
        with pytest.raises(ValueError, match="256 colours"):
            lut_from_hex("00" * 6 * 255)
        with pytest.raises(ValueError, match="hexadecimal"):
            lut_from_hex("zz" * 3 * 256)
