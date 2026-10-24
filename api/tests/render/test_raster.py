import base64
import struct
import zlib

import numpy as np
import pytest

from sar_sim.render.raster import (
    block_max,
    clamp_view,
    db_gray,
    decimation_stride,
    encode_png_gray,
    png_data_url,
    to_gray,
)


class TestClampView:
    def test_none_selects_everything(self):
        assert clamp_view(10, 20, None) == (0, 10, 0, 20)

    def test_inside(self):
        assert clamp_view(10, 20, (2, 3, 4, 5)) == (2, 3, 4, 5)

    def test_clips_counts(self):
        assert clamp_view(10, 20, (8, 50, 15, 50)) == (8, 2, 15, 5)

    def test_clips_starts(self):
        assert clamp_view(10, 20, (99, 5, 99, 5)) == (9, 1, 19, 1)


class TestDecimationStride:
    def test_values(self):
        assert decimation_stride(1) == 1
        assert decimation_stride(1024) == 1
        assert decimation_stride(1025) == 2
        # ceil(4591 / 1024) = ceil(4.48) = 5
        assert decimation_stride(4591) == 5

    def test_validation(self):
        with pytest.raises(ValueError, match="count"):
            decimation_stride(0)
        with pytest.raises(ValueError, match="max_pixels"):
            decimation_stride(10, 0)


class TestToGray:
    def test_endpoints_and_clipping(self):
        result = to_gray(np.array([-2.0, -1.0, 0.0, 1.0, 5.0]), -1.0, 1.0)
        assert result.dtype == np.uint8
        # (x - lo) / (hi - lo) * 255 = 0, 0, 127.5 -> 128, 255, 255
        np.testing.assert_array_equal(result, [0, 0, 128, 255, 255])

    def test_validation(self):
        with pytest.raises(ValueError, match="hi must be > lo"):
            to_gray(np.zeros(2), 1.0, 1.0)


class TestEncodePng:
    def test_round_trip(self):
        pixels = np.array([[0, 128, 255], [10, 20, 30]], dtype=np.uint8)
        data = encode_png_gray(pixels)
        assert data.startswith(b"\x89PNG\r\n\x1a\n")
        # IHDR: length 13, then width, height, depth 8, color type 0
        assert data[12:16] == b"IHDR"
        width, height, depth, color = struct.unpack(">IIBB", data[16:26])
        assert (width, height, depth, color) == (3, 2, 8, 0)
        idat = data.index(b"IDAT")
        length = struct.unpack(">I", data[idat - 4 : idat])[0]
        raw = zlib.decompress(data[idat + 4 : idat + 4 + length])
        rows = np.frombuffer(raw, dtype=np.uint8).reshape(2, 4)
        assert np.all(rows[:, 0] == 0)
        np.testing.assert_array_equal(rows[:, 1:], pixels)
        assert data.endswith(b"IEND\xaeB`\x82")

    def test_validation(self):
        with pytest.raises(ValueError, match="2D uint8"):
            encode_png_gray(np.zeros((2, 2), dtype=float))
        with pytest.raises(ValueError, match="2D uint8"):
            encode_png_gray(np.zeros(4, dtype=np.uint8))
        with pytest.raises(ValueError, match="empty"):
            encode_png_gray(np.zeros((0, 3), dtype=np.uint8))


class TestPngDataUrl:
    def test_prefix_and_payload(self):
        pixels = np.zeros((2, 2), dtype=np.uint8)
        url = png_data_url(pixels)
        prefix = "data:image/png;base64,"
        assert url.startswith(prefix)
        assert base64.b64decode(url[len(prefix) :]) == encode_png_gray(pixels)


class TestBlockMax:
    def test_values(self):
        x = np.arange(12).reshape(3, 4)
        # blocks of 2 rows x 3 columns; the edge is padded by repeating the border
        np.testing.assert_array_equal(block_max(x, 2, 3), [[6, 7], [10, 11]])

    def test_shape_is_the_ceiling(self):
        assert block_max(np.ones((10, 7)), 4, 3).shape == (3, 3)

    def test_unit_strides_keep_the_array(self):
        x = np.arange(6).reshape(2, 3)
        np.testing.assert_array_equal(block_max(x, 1, 1), x)

    def test_validation(self):
        with pytest.raises(ValueError, match="2D"):
            block_max(np.ones(4), 1, 1)
        with pytest.raises(ValueError, match="Strides"):
            block_max(np.ones((2, 2)), 0, 1)


class TestDbGray:
    def test_levels(self):
        # -20 dB -> round(255 * 30/50) = 153; -40 dB -> round(255 * 10/50) = 51
        out = db_gray(np.array([1.0, 0.1, 0.01, 0.0]), 1.0, 50.0)
        np.testing.assert_array_equal(out, [255, 153, 51, 0])
        assert out.dtype == np.uint8

    def test_zero_peak_is_black(self):
        np.testing.assert_array_equal(db_gray(np.zeros((2, 2)), 0.0), np.zeros((2, 2)))

    def test_dynamic_range_must_be_positive(self):
        with pytest.raises(ValueError, match="dynamic_range_db"):
            db_gray(np.ones(2), 1.0, 0.0)
