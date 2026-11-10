"""Transform blocks: range and azimuth FFT and IFFT of the processing matrix."""

from dataclasses import replace

from sar_sim.core.blocks import Domains, ProcessingData, block
from sar_sim.core.quantity import field_param
from sar_sim.core.registry import Param, Step, stage
from sar_sim.core.scenario import Antenna, Platform
from sar_sim.primitives.geometry.acquisition import wavelength
from sar_sim.primitives.geometry.azimuth import doppler_centroid
from sar_sim.primitives.processing.transforms import (
    fourier_transform_axis,
    frequency_center_bin,
    inverse_fourier_transform_axis,
    padded_length,
)

_PADDING = Param("zero_padding", unit="", description="pad to N >= 2n with small prime factors")

_ZERO_PAD_RANGE = Step(
    title="Zero-pad each range line",
    text=(
        r"Each range line of $n$ samples is padded with zeros to $N$, the shortest fast FFT "
        r"length of at least $2n$. Without padding the correlation of range compression wraps "
        r"around the ends of the line."
    ),
    equation=r"N = \min\left\{m \ge 2n : m = 2^{a}3^{b}5^{c}7^{d}11^{e}\right\}",
    primitives=(padded_length,),
)
_ZERO_PAD_AZIMUTH = Step(
    title="Zero-pad each azimuth line",
    text=(
        r"Each azimuth line of $n$ pulses is padded with zeros to $N$, the shortest fast FFT "
        r"length of at least $2n$, so that the azimuth correlation does not wrap around."
    ),
    equation=r"N = \min\left\{m \ge 2n : m = 2^{a}3^{b}5^{c}7^{d}11^{e}\right\}",
    primitives=(padded_length,),
)


def _require(data: ProcessingData, block_name: str, axis: str, domain: str) -> None:
    """Raise ValueError unless ``axis`` of ``data`` is in ``domain``."""
    have = getattr(data, axis).domain
    if have != domain:
        raise ValueError(f"{block_name} needs {axis} {domain} data, got {axis} {have}.")


@block(
    name="range_fft",
    title="Range FFT",
    category="transform",
    accepts=Domains("time", None),
    produces=Domains("frequency", None),
    chunk="rows",
)
@stage(
    name="range_fft",
    title="Range FFT",
    params=[_PADDING],
    primitives=[padded_length, fourier_transform_axis],
    steps=(
        _ZERO_PAD_RANGE,
        Step(
            title="Transform along fast time",
            text=(
                r"An FFT along every row moves the data to range frequency $f_\tau$, scaled "
                r"like the continuous transform."
            ),
            equation=(
                r"S(f_\tau, \eta) = \Delta\tau \sum_{n} s(\tau_n, \eta)\, e^{-j2\pi f_\tau \tau_n}"
            ),
            primitives=(fourier_transform_axis,),
        ),
    ),
)
def range_fft(data: ProcessingData, zero_padding: bool = True) -> ProcessingData:
    """Fourier transform along fast time, with optional zero padding of every range line.

    Parameters
    ----------
    data : ProcessingData
        Matrix with a range time axis.
    zero_padding : bool, default True
        Pad every range line to ``padded_length``.

    Returns
    -------
    ProcessingData
        Matrix with a range frequency axis of the padded length.

    Raises
    ------
    ValueError
        If the range axis is not in the time domain.
    """
    _require(data, "range_fft", "range", "time")
    length = padded_length(data.range.length, zero_padding)
    spectrum = fourier_transform_axis(data.data, data.range.rate, 1, length)
    return replace(
        data,
        data=spectrum,
        range=replace(data.range, domain="frequency", length=length, center_bin=0),
    )


@block(
    name="range_ifft",
    title="Range IFFT",
    category="transform",
    accepts=Domains("frequency", None),
    produces=Domains("time", None),
    chunk="rows",
)
@stage(
    name="range_ifft",
    title="Range IFFT",
    primitives=[inverse_fourier_transform_axis],
    steps=(
        Step(
            title="Back to fast time",
            text=(
                r"The inverse FFT along every row returns to fast time; the zero-padded tail is "
                r"dropped so each line keeps its $n$ samples."
            ),
            equation=(
                r"s(\tau_n, \eta) = \Delta f \sum_{k} S(f_k, \eta)\, e^{j2\pi f_k \tau_n}, "
                r"\quad n < n_{in}"
            ),
            primitives=(inverse_fourier_transform_axis,),
        ),
    ),
)
def range_ifft(data: ProcessingData) -> ProcessingData:
    """Inverse Fourier transform along fast time, dropping the zero-padded tail.

    Parameters
    ----------
    data : ProcessingData
        Matrix with a range frequency axis.

    Returns
    -------
    ProcessingData
        Matrix with a range time axis of the original number of samples.

    Raises
    ------
    ValueError
        If the range axis is not in the frequency domain.
    """
    _require(data, "range_ifft", "range", "frequency")
    num_time = data.range.num_time
    signal = inverse_fourier_transform_axis(
        data.data, data.range.rate, 1, num_time, data.range.center_bin
    )
    return replace(
        data,
        data=signal,
        range=replace(data.range, domain="time", length=num_time, center_bin=0),
    )


@block(
    name="azimuth_fft",
    title="Azimuth FFT",
    category="transform",
    accepts=Domains(None, "time"),
    produces=Domains(None, "frequency"),
    scenario=("platform", "antenna"),
    chunk="columns",
)
@stage(
    name="azimuth_fft",
    title="Azimuth FFT",
    params=[
        _PADDING,
        field_param(Platform, "squint"),
        field_param(Platform, "velocity"),
        field_param(Antenna, "carrier_frequency"),
    ],
    primitives=[
        padded_length,
        wavelength,
        doppler_centroid,
        frequency_center_bin,
        fourier_transform_axis,
    ],
    steps=(
        _ZERO_PAD_AZIMUTH,
        Step(
            title="Centre the Doppler axis",
            text=(
                r"The PRF samples the Doppler spectrum, so frequencies repeat every PRF. A "
                r"squinted beam centres the band on $f_{\eta c} = 2V_r\sin\theta_{r,c}/\lambda$ "
                r"(273.6 Hz in the default scene, with a 442.9 Hz band that would wrap around "
                r"$+\mathrm{PRF}/2 = 300$ Hz), so the axis is chosen around $f_{\eta c}$ and "
                r"the band stays in one piece. After the Squint correction block the band is "
                r"already centred on 0 Hz, so $k_c = 0$."
            ),
            equation=(
                r"k_c = \left\lfloor \frac{f_{\eta c} N}{\mathrm{PRF}} + \frac{1}{2} "
                r"\right\rfloor, \quad f_k = \left(k + k_c - \lfloor N/2 \rfloor\right)"
                r"\frac{\mathrm{PRF}}{N}"
            ),
            primitives=(wavelength, doppler_centroid, frequency_center_bin),
        ),
        Step(
            title="Transform along slow time",
            text=(
                r"An FFT along every column gives the range-Doppler domain, where RCMC and "
                r"azimuth compression act."
            ),
            equation=(
                r"S(\tau, f_\eta) = \Delta\eta \sum_{n} s(\tau, \eta_n)\, e^{-j2\pi f_\eta \eta_n}"
            ),
            primitives=(fourier_transform_axis,),
        ),
    ),
)
def azimuth_fft(
    data: ProcessingData,
    platform: Platform,
    antenna: Antenna,
    *,
    zero_padding: bool = True,
) -> ProcessingData:
    """Fourier transform along slow time on an axis centred on the Doppler centroid.

    Parameters
    ----------
    data : ProcessingData
        Matrix with an azimuth time axis.
    platform : Platform
        Reads the squint theta_{r,c} (rad) and the velocity V_r (m/s, > 0).
    antenna : Antenna
        Reads the carrier f_0 (Hz, > 0).
    zero_padding : bool, default True
        Pad every azimuth line to ``padded_length``.

    Returns
    -------
    ProcessingData
        Matrix with an azimuth frequency axis of the padded length.

    Raises
    ------
    ValueError
        If the azimuth axis is not in the time domain or the geometry is invalid.
    """
    _require(data, "azimuth_fft", "azimuth", "time")
    length = padded_length(data.azimuth.length, zero_padding)
    # Squint-corrected data already have their Doppler band at 0 Hz.
    centroid = (
        0.0
        if data.squint_corrected
        else doppler_centroid(
            platform.velocity, platform.squint, wavelength(antenna.carrier_frequency)
        )
    )
    center_bin = frequency_center_bin(centroid, data.azimuth.rate, length)
    spectrum = fourier_transform_axis(data.data, data.azimuth.rate, 0, length, center_bin)
    return replace(
        data,
        data=spectrum,
        azimuth=replace(data.azimuth, domain="frequency", length=length, center_bin=center_bin),
    )


@block(
    name="azimuth_ifft",
    title="Azimuth IFFT",
    category="transform",
    accepts=Domains(None, "frequency"),
    produces=Domains(None, "time"),
    chunk="columns",
)
@stage(
    name="azimuth_ifft",
    title="Azimuth IFFT",
    primitives=[inverse_fourier_transform_axis],
    steps=(
        Step(
            title="Back to slow time",
            text=(
                r"The inverse FFT along every column returns to slow time; the zero-padded tail "
                r"is dropped so each column keeps its $n$ pulses."
            ),
            equation=(
                r"s(\tau, \eta_n) = \Delta f \sum_{k} S(\tau, f_k)\, e^{j2\pi f_k \eta_n}, "
                r"\quad n < n_{in}"
            ),
            primitives=(inverse_fourier_transform_axis,),
        ),
    ),
)
def azimuth_ifft(data: ProcessingData) -> ProcessingData:
    """Inverse Fourier transform along slow time, dropping the zero-padded tail.

    Parameters
    ----------
    data : ProcessingData
        Matrix with an azimuth frequency axis.

    Returns
    -------
    ProcessingData
        Matrix with an azimuth time axis of the original number of pulses.

    Raises
    ------
    ValueError
        If the azimuth axis is not in the frequency domain.
    """
    _require(data, "azimuth_ifft", "azimuth", "frequency")
    num_time = data.azimuth.num_time
    signal = inverse_fourier_transform_axis(
        data.data, data.azimuth.rate, 0, num_time, data.azimuth.center_bin
    )
    return replace(
        data,
        data=signal,
        azimuth=replace(data.azimuth, domain="time", length=num_time, center_bin=0),
    )
