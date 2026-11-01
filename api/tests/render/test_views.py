import math

import numpy as np
import pytest

from sar_sim.core.blocks import AxisState, ProcessingData
from sar_sim.render.views import axis_out, render_image, render_node_view


def _data(rows=3000, cols=2000) -> ProcessingData:
    rng = np.random.default_rng(0)
    values = (rng.standard_normal((rows, cols)) + 1j * rng.standard_normal((rows, cols))).astype(
        np.complex64
    )
    return ProcessingData(
        data=values,
        azimuth=AxisState("time", 600.0, 0, rows, rows),
        range=AxisState("time", 120e6, 0, cols, cols),
    )


class TestRenderNodeView:
    def test_decimates_to_at_most_1024_pixels(self):
        view = render_node_view(_data())
        assert (view.num_rows, view.num_cols) == (3000, 2000)
        assert (view.row_stride, view.col_stride) == (3, 2)
        assert (view.image_height, view.image_width) == (1000, 1000)
        assert view.magnitude_png.startswith("data:image/png;base64,")

    def test_peak_is_the_matrix_maximum(self):
        data = _data(200, 100)
        assert render_node_view(data).peak_magnitude == pytest.approx(np.abs(data.data).max())


class TestRenderImage:
    def test_phase_limit_is_pi(self):
        image = render_image(_data(), "phase", (0, 3000), (0, 2000))
        assert image.limit == pytest.approx(math.pi)
        assert (image.row_stride, image.col_stride) == (3, 2)

    def test_window_is_reported(self):
        image = render_image(_data(), "real", (10, 110), (20, 60))
        assert (image.row_start, image.row_stop, image.col_start, image.col_stop) == (
            10,
            110,
            20,
            60,
        )
        assert (image.image_height, image.image_width) == (100, 40)


class TestAxisOut:
    def test_time_axis(self):
        axis = axis_out(AxisState("time", 120e6, 23382, 1231, 1231))
        assert axis.domain == "time"
        assert axis.start == pytest.approx(23382 / 120e6)
        assert axis.step == pytest.approx(1 / 120e6)
        assert axis.count == 1231

    def test_frequency_axis(self):
        axis = axis_out(AxisState("frequency", 600.0, -3551, 4591, 9216, center_bin=4203))
        assert axis.domain == "frequency"
        assert axis.start == pytest.approx((4203 - 9216 // 2) * 600.0 / 9216)
        assert axis.step == pytest.approx(600.0 / 9216)
        assert axis.count == 9216
