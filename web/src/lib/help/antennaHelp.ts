import type { HelpContent } from "./types";

// Quoted defaults follow DEFAULT_ANTENNA_PARAMS; the measured values come from the antenna_design stage.

/** "?" help of the Antenna parameter panel, one entry per section. */
export const ANTENNA_SECTION_HELP = {
  carrier: {
    summary:
      "The carrier frequency $f_0$ sets the wavelength $\\lambda = c/f_0$ (3.19 cm at 9.4 GHz). Every beam angle scales with $\\lambda/L$, and Scene and Processing use this carrier.",
    equation: "\\lambda = \\frac{c}{f_0}",
  },
  mode: {
    summary:
      "How the beam is defined. Ideal is a uniformly lit $L_a \\times W_a$ aperture with the closed-form $\\theta_{3dB} = 0.886\\,\\lambda/D$ and a sinc² main lobe. Phased array is $N \\times N$ elements with a taper, whose $\\theta_{3dB}$ and first null are measured on the pattern. Each mode keeps its own values.",
    fields: [
      {
        label: "Ideal aperture (sinc²)",
        text: "The antenna is one uniform aperture. The beamwidth follows the closed form, and the echo uses the main lobe only.",
      },
      {
        label: "Phased array",
        text: "The antenna is a grid of elements, separable in azimuth and elevation, with the same array on transmit and receive. There is no electronic steering.",
      },
      {
        label: "Match ideal aperture",
        text: "Resizes both planes so that $N d$ equals the ideal $L_a$ and $W_a$: $N = \\operatorname{round}(2L/\\lambda)$ and $d = L/N$, which gives about $\\lambda/2$ spacing.",
        equation: "N = \\operatorname{round}\\!\\left(\\frac{2L}{\\lambda}\\right), \\quad d = \\frac{L}{N}",
      },
    ],
  },
  aperture: {
    summary:
      "Size of the ideal uniform aperture. $L_a$ sets the azimuth beam and with it the Doppler bandwidth and the azimuth resolution; $W_a$ sets the elevation beam and with it the swath.",
    fields: [
      {
        label: "Length $L_a$ (m, azimuth)",
        text: "Along-track size. A longer antenna narrows the azimuth beam, so each target is seen for fewer pulses and the azimuth resolution is coarser: $\\rho_a = L_a/2$. The default is 1 m.",
        equation: "\\rho_a = \\frac{L_a}{2}",
      },
      {
        label: "Height $W_a$ (m, elevation)",
        text: "Cross-track size. A taller antenna narrows the elevation beam and shrinks the swath. The default 0.24 m gives the 10 km slant swath of the handout's Table 2.",
      },
    ],
  },
  weights: {
    summary:
      "The amplitude $a_m$ of each element, drawn as bars. Drag across the bars to paint them: the plane switches to Custom, and the pattern updates when you release. Only the shape matters, because the array factor divides by $\\sum a_m$.",
    equation: "AF(u) = \\frac{\\sum_m a_m\\, e^{j 2\\pi x_m u/\\lambda}}{\\sum_m a_m}",
    fields: [
      {
        label: "Paint",
        text: "Press and drag. Each bar under the pointer takes the pointer height, from 0 to 1, and a fast drag fills the bars in between. A stroke that would leave every bar at 0 is discarded.",
      },
      {
        label: "Mirror",
        text: "On by default. Painting element $m$ also paints element $N-1-m$, so the taper stays symmetric, as the formula tapers are. With real weights the power pattern is symmetric either way, but an asymmetric taper tends to fill in the nulls.",
      },
      {
        label: "Reset to <taper>",
        text: "Drops the custom weights and returns to the formula taper they started from, with its settings.",
      },
      {
        label: "Copy",
        text: "Puts the shown weights on the clipboard as a comma-separated list with 4 decimals, for any taper.",
      },
      {
        label: "Paste…",
        text: "Values ≥ 0 separated by commas, semicolons, spaces or new lines, with a point for decimals. They are divided by their maximum, and their count sets $N$. The spacing $d$ stays, so $L = N d$ changes.",
      },
      {
        label: "Changing N",
        text: "Custom weights are resampled to the new number of elements, by linear interpolation from end to end.",
      },
    ],
  },
  azimuth: {
    summary:
      "The array along track. $N$ elements spaced by $d$ make a physical length $L = N d$; the taper weights the elements. The azimuth beam sets the Doppler bandwidth and the azimuth resolution.",
    equation: "L = N\\,d",
    fields: [
      {
        label: "Elements $N$",
        text: "Number of elements, 1 to 1024. At a fixed spacing, more elements make a longer array and a narrower beam. Custom weights are resampled. The default is 64.",
      },
      {
        label: "Spacing $d$ (mm)",
        text: "Distance between element centres. Keep $d/\\lambda < 1$ so that no grating lobe appears in visible space at broadside; $\\lambda/2$ is the usual choice. With $d$ at or above $\\lambda$ the pattern repeats, and the panel warns about it. The default 15.625 mm is 0.49 $\\lambda$ at 9.4 GHz.",
      },
      {
        label: "Taper",
        text: "Amplitude weighting of the elements. uniform: the narrowest beam and the highest sidelobes (−13.3 dB). The other tapers lower the sidelobes and widen the main lobe, and lose some gain (the taper efficiency $\\eta$). hamming and hann: fixed tapers. taylor and chebyshev: set by a sidelobe level. kaiser: set by $\\beta$. custom: the weights you paint or paste on the plane card (see its \"?\").",
      },
      {
        label: "Taylor $\\bar{n}$ and sidelobe level (taylor only)",
        text: "The design sidelobe level in dB below the peak and the number $\\bar{n}$ of near-in sidelobes held close to it. A lower level widens the main lobe. 4 suits a 30 dB level.",
      },
      {
        label: "Chebyshev sidelobe level (chebyshev only)",
        text: "All sidelobes sit at the same level, in dB below the peak. It gives the narrowest main lobe for that level.",
      },
      {
        label: "Kaiser $\\beta$ (kaiser only)",
        text: "How strongly the Kaiser window tapers, as in Signal. $\\beta = 0$ is uniform; a larger $\\beta$ lowers the sidelobes and widens the main lobe. The default is 2.5.",
      },
    ],
  },
  elevation: {
    summary:
      "The array across track. $N$ elements spaced by $d$ make a physical length $L = N d$; the taper weights the elements. The elevation beam sets the swath and the range illumination.",
    equation: "L = N\\,d",
    fields: [
      {
        label: "Elements $N$",
        text: "Number of elements, 1 to 1024. At a fixed spacing, more elements make a taller array and a narrower beam. Custom weights are resampled. The default is 15.",
      },
      {
        label: "Spacing $d$ (mm)",
        text: "Distance between element centres. Keep $d/\\lambda < 1$ so that no grating lobe appears in visible space at broadside; $\\lambda/2$ is the usual choice. The default 16 mm is 0.51 $\\lambda$ at 9.4 GHz.",
      },
      {
        label: "Taper",
        text: "Amplitude weighting of the elements. uniform: the narrowest beam and the highest sidelobes. The other tapers lower the sidelobes and widen the main lobe, and lose some gain (the taper efficiency $\\eta$). custom: the weights you paint or paste on the plane card (see its \"?\").",
      },
      {
        label: "Taylor $\\bar{n}$ and sidelobe level (taylor only)",
        text: "The design sidelobe level in dB below the peak and the number $\\bar{n}$ of near-in sidelobes held close to it. A lower level widens the main lobe.",
      },
      {
        label: "Chebyshev sidelobe level (chebyshev only)",
        text: "All sidelobes sit at the same level, in dB below the peak.",
      },
      {
        label: "Kaiser $\\beta$ (kaiser only)",
        text: "How strongly the Kaiser window tapers. $\\beta = 0$ is uniform; a larger $\\beta$ lowers the sidelobes and widens the main lobe.",
      },
    ],
  },
} satisfies Record<string, HelpContent>;

/** "?" help of the metrics under each plane's cuts, and of the directivity. */
export const ANTENNA_METRIC_HELP = {
  beamwidth: {
    summary:
      "Half-power width $\\theta_{3dB}$ of the one-way pattern, measured on the pattern. It sets the footprint on the ground, the Doppler bandwidth and the azimuth resolution, through the equivalent length below.",
    equation: "\\Delta f_{dop} = \\frac{2V_r\\cos\\theta_{r,c}\\,\\theta_{3dB}}{\\lambda}",
  },
  support: {
    summary:
      "Angle $\\theta_s$ of the first null of the one-way pattern. The simulated echo uses only the main lobe, $|\\theta| < \\theta_s$, so it also sets how many pulses see each target. Sidelobes beyond it are not simulated.",
  },
  nullToNull: {
    summary: "Width of the main lobe between its first nulls, $2\\theta_s$.",
    equation: "2\\theta_s",
  },
  length: {
    summary: "Physical length $L$ of the plane: $N d$ for the array, $L_a$ or $W_a$ for the ideal aperture.",
    equation: "L = N\\,d",
  },
  equivalentLength: {
    summary:
      "The aperture length that the handout's closed-form formulas would need to give the measured $\\theta_{3dB}$. A taper makes it shorter than $L$. The azimuth resolution is $\\rho_a = L_{eq}/2$.",
    equation: "L_{eq} = \\frac{0.886\\,\\lambda}{\\theta_{3dB}}, \\quad \\rho_a = \\frac{L_{eq}}{2}",
  },
  spacing: {
    summary:
      "Element spacing in wavelengths. Below 1 there is no grating lobe in visible space at broadside; at 1 or above the pattern repeats at angles where the element phases align again, and the badge turns amber. Grating lobes are shown but not simulated.",
    fields: [
      {
        label: "< 1",
        text: "No grating lobe in visible space at broadside.",
      },
      {
        label: "grating lobes",
        text: "$d/\\lambda \\ge 1$: the cut shows copies of the main lobe. The echo uses the main lobe only.",
      },
    ],
  },
  pslr: {
    summary:
      "Peak sidelobe ratio: the highest sidelobe relative to the main-lobe peak, in dB. Sidelobes are shown only; the echo uses the main lobe. — means the pattern has no sidelobe in the cut.",
    equation: "\\mathrm{PSLR} = 10\\log_{10}\\frac{\\max_{\\text{sidelobes}} p^2}{p^2_{peak}}",
  },
  islr: {
    summary:
      "Integrated sidelobe ratio: the power outside the main lobe over the power inside it, in dB. Shown only, not simulated.",
    equation: "\\mathrm{ISLR} = 10\\log_{10}\\frac{P_{total} - P_{main}}{P_{main}}",
  },
  efficiency: {
    summary:
      "Taper efficiency $\\eta$: the gain a taper loses against uniform weights ($\\eta = 1$). A lower sidelobe level means a lower $\\eta$.",
    equation: "\\eta = \\frac{\\left(\\sum a_m\\right)^2}{N\\sum a_m^2}",
  },
  directivity: {
    summary:
      "Peak gain of the aperture in dBi, from the aperture formula with the taper efficiency of each plane. Information only: no radar equation uses it yet.",
    equation: "D = \\frac{4\\pi\\,L\\,W\\,\\eta_{az}\\,\\eta_{el}}{\\lambda^2}",
  },
} satisfies Record<string, HelpContent>;
