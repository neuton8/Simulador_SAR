import base64
import struct
import zlib

import numpy as np
import pytest

from sar_sim.render.colormaps import VIRIDIS
from sar_sim.render.raster import (
    apply_colormap,
    block_max,
    db_gray,
    decimation_stride,
    encode_png_gray,
    encode_png_rgb,
    png_data_url,
    to_gray,
)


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


class TestEncodePngRgb:
    def test_round_trip(self):
        pixels = np.arange(18, dtype=np.uint8).reshape(2, 3, 3)
        data = encode_png_rgb(pixels)
        assert data.startswith(b"\x89PNG\r\n\x1a\n")
        width, height, depth, color = struct.unpack(">IIBB", data[16:26])
        assert (width, height, depth, color) == (3, 2, 8, 2)
        idat = data.index(b"IDAT")
        length = struct.unpack(">I", data[idat - 4 : idat])[0]
        raw = zlib.decompress(data[idat + 4 : idat + 4 + length])
        rows = np.frombuffer(raw, dtype=np.uint8).reshape(2, 10)
        assert np.all(rows[:, 0] == 0)
        np.testing.assert_array_equal(rows[:, 1:], pixels.reshape(2, 9))
        assert data.endswith(b"IEND\xaeB`\x82")

    def test_validation(self):
        with pytest.raises(ValueError, match="uint8"):
            encode_png_rgb(np.zeros((2, 2), dtype=np.uint8))
        with pytest.raises(ValueError, match="uint8"):
            encode_png_rgb(np.zeros((2, 2, 4), dtype=np.uint8))
        with pytest.raises(ValueError, match="uint8"):
            encode_png_rgb(np.zeros((2, 2, 3), dtype=float))
        with pytest.raises(ValueError, match="empty"):
            encode_png_rgb(np.zeros((0, 2, 3), dtype=np.uint8))


class TestApplyColormap:
    def test_endpoints(self):
        out = apply_colormap(np.array([[0, 255]], dtype=np.uint8), VIRIDIS)
        np.testing.assert_array_equal(out, [[[68, 1, 84], [253, 231, 37]]])

    def test_validation(self):
        with pytest.raises(ValueError, match="gray"):
            apply_colormap(np.zeros((2, 2)), VIRIDIS)
        with pytest.raises(ValueError, match="lut"):
            apply_colormap(np.zeros((2, 2), dtype=np.uint8), VIRIDIS[:255])


class TestPngDataUrl:
    def test_prefix_and_payload(self):
        pixels = np.zeros((2, 2), dtype=np.uint8)
        url = png_data_url(pixels)
        prefix = "data:image/png;base64,"
        assert url.startswith(prefix)
        assert base64.b64decode(url[len(prefix) :]) == encode_png_gray(pixels)

    def test_truecolour_for_a_3d_array(self):
        pixels = np.zeros((2, 2, 3), dtype=np.uint8)
        url = png_data_url(pixels)
        assert base64.b64decode(url.split(",", 1)[1]) == encode_png_rgb(pixels)


def _reference_block_max(x, rs, cs):
    rows, cols = x.shape
    padded = np.pad(x, ((0, -rows % rs), (0, -cols % cs)), mode="edge")
    return padded.reshape(padded.shape[0] // rs, rs, padded.shape[1] // cs, cs).max(axis=(1, 3))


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

    @pytest.mark.parametrize("shape", [(1, 1), (7, 5), (10, 10), (9, 13)])
    @pytest.mark.parametrize("strides", [(1, 1), (2, 3), (4, 4), (3, 5), (9, 13)])
    def test_matches_edge_padding(self, shape, strides):
        x = np.random.default_rng(1).standard_normal(shape).astype(np.float32)
        out = block_max(x, *strides)
        np.testing.assert_array_equal(out, _reference_block_max(x, *strides))
        assert out.dtype == np.float32

    def test_input_is_not_modified(self):
        x = np.arange(20.0).reshape(4, 5)
        copy = x.copy()
        block_max(x, 3, 2)
        np.testing.assert_array_equal(x, copy)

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

    def test_default_range_is_40_db(self):
        np.testing.assert_array_equal(db_gray(np.array([1.0, 0.01]), 1.0), [255, 0])

    def test_zero_peak_is_black(self):
        np.testing.assert_array_equal(db_gray(np.zeros((2, 2)), 0.0), np.zeros((2, 2)))

    def test_dynamic_range_must_be_positive(self):
        with pytest.raises(ValueError, match="dynamic_range_db"):
            db_gray(np.ones(2), 1.0, 0.0)
