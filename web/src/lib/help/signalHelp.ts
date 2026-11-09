import type { HelpContent } from "./types";

// Quoted defaults follow DEFAULT_SIGNAL_PARAMS; badge thresholds follow DerivedValues.

/** "?" help of the Signal parameter panel, one entry per section. */
export const SIGNAL_SECTION_HELP = {
  pulse: {
    summary:
      "The transmitted linear FM pulse (chirp). Its duration and slope set the bandwidth $B$, and $B$ sets how narrow the compressed peak can be. The defaults give $B = 100$ MHz, $\\mathrm{TBP} = 1000$ and $\\alpha_{os} = 1.2$.",
    fields: [
      {
        label: "Pulse duration $T$ (µs)",
        text: "How long the chirp lasts. With the chirp rate it fixes the bandwidth $B = |K|\\,T$ and the time–bandwidth product $\\mathrm{TBP} = |K|\\,T^2$, which is the compression ratio. At a fixed $K$, a longer pulse sweeps a wider band, so the compressed peak gets narrower; it also has more samples, $N_p = T f_s$. The 3 dB width of the compressed peak is $\\rho$ below, with $\\gamma_w = 1$ for the rectangular window.",
        equation: "\\rho = \\frac{0.886\\,\\gamma_w}{|K|\\,T}",
      },
      {
        label: "Chirp rate $K$ (MHz/µs)",
        text: "Slope of the instantaneous frequency, $f(t) = K\\,t$: how many MHz the pulse sweeps per µs. A positive $K$ sweeps up and a negative one sweeps down (down-chirp); the compressed peak has the same shape either way. Only $|K|$ enters the bandwidth.",
      },
      {
        label: "Sampling rate $f_s$ (MHz)",
        text: "Complex (I/Q) sampling rate of the pulse and the echo. It must exceed the bandwidth: the oversampling ratio $\\alpha_{os}$ below is typically 1.1 to 1.4, and below 1 the spectrum aliases. A higher $f_s$ puts more samples inside each resolution cell (the IRW in samples, in the quality table) at a higher computing cost.",
        equation: "\\alpha_{os} = \\frac{f_s}{B} = \\frac{f_s}{|K|\\,T}",
      },
    ],
  },
  compression: {
    summary:
      "Pulse compression on reception: the echo spectrum is multiplied by the matched filter $H(f)$ and transformed back, which collapses the long chirp into a narrow peak at the target delay. The matched-filter window is part of $H(f)$: tapering the band edges lowers the sidelobes of the compressed peak but widens its main lobe by the factor $\\gamma_w$ (IRW broadening in the quality table). The transmitted pulse and the echo are never weighted: the transmitter's power amplifier runs saturated and sends a constant envelope. On the Processing canvas, Range compression takes the filter design and the window from here, and Azimuth compression the window, while their Same as Signal switch is on.",
    fields: [
      {
        label: "Matched filter design",
        text: "How $H(f)$ is built. replica: the conjugate spectrum of the windowed, sampled chirp (below), so it matches the simulated echo exactly. analytic: the closed form $H(f) = W(f)\\,e^{j\\pi f^2/K}$ from the principle of stationary phase. That form is accurate for TBP > 100; for a shorter chirp the true spectrum ripples (compare the Spectrum magnitude plot) and the analytic filter no longer matches it exactly.",
        equation: "H(f) = \\left\\{\\mathcal{F}\\left[w(t)\\,s(t)\\right]\\right\\}^{*}",
      },
      {
        label: "Matched-filter window",
        text: "The taper shape. rectangular: no weighting, the narrowest peak ($\\rho = 0.886/B$) but a first sidelobe at −13.3 dB. hamming and hann: fixed tapers with much lower sidelobes and a wider peak. kaiser and taylor: tunable with the fields below. The replica filter weights the chirp over $T$ in time and the analytic filter weights the spectrum over $B$; for a chirp both taper the band, because time maps to frequency through $f = K\\,t$.",
      },
      {
        label: "Kaiser roll-off $\\beta$ (kaiser only)",
        text: "How strongly the Kaiser window tapers. $\\beta = 0$ is the rectangular window; a larger $\\beta$ lowers the sidelobes and widens the main lobe. The default 2.5 is a common compromise in SAR processing.",
      },
      {
        label: "Taylor $\\bar{n}$ (taylor only)",
        text: "Number of near-in sidelobes the Taylor design controls: the first $\\bar{n} - 1$ sidelobes stay close to the design level, and the farther ones decay as for the rectangular window. If $\\bar{n}$ is too small for the chosen level, the taper is no longer monotonic and rises again near its edges; 4 suits a 30 dB level.",
      },
      {
        label: "Taylor sidelobe level (dB, taylor only)",
        text: "Design peak sidelobe level, in dB below the peak: 30 asks for sidelobes near −30 dB, so the measured PSLR lands close to −30 dB. A higher value lowers the sidelobes and widens the main lobe.",
      },
      {
        label: "Target delay $t_0$ (ns)",
        text: "Delay of the simulated point-target echo, measured from the center of the time axis; the compressed peak lands at $t = t_0$. A delay that is not a multiple of the sample spacing $1/f_s$ (8.33 ns by default) puts the true peak between samples, which tests how well the interpolated chip recovers its position and height.",
      },
    ],
  },
  pointTarget: {
    summary:
      "How the compressed peak is measured. A short chip around the strongest sample is cut out and upsampled, and the IRW, PSLR and ISLR of the quality table are read from that interpolated chip.",
    fields: [
      {
        label: "Chip size $M$ (samples)",
        text: "Number of samples cut around the coarse peak, $M/2$ on each side. The chip must hold the main lobe and several sidelobes: PSLR needs at least one sidelobe on each side, and ISLR sums only the sidelobe power inside the chip, so a larger chip gives a more complete ISLR. A metric shown as — could not be measured inside the chip; increase the chip size. With the defaults, 32 samples span about 25 IRW.",
      },
      {
        label: "Interpolation factor $U$",
        text: "Upsampling of the chip by FFT zero padding: the $M$ samples become $U M$ points, $U$ times closer. The peak, the −3 dB crossings of the IRW and the sidelobe maxima are read on this finer grid, so a larger $U$ measures them more precisely, at a higher computing cost. With the defaults the grid step is 8.33 ns / 16 ≈ 0.52 ns.",
        equation: "\\Delta\\tilde{t} = \\frac{1}{U f_s}",
      },
      {
        label: "Main-lobe width $\\alpha$ (× IRW, for ISLR)",
        text: "Width of the region the ISLR counts as main lobe, in multiples of the measured IRW: power within $\\pm\\alpha\\,\\mathrm{IRW}/2$ of the peak is main lobe, and the rest of the chip is sidelobe. The default 2.8 takes 1.4 IRW on each side of the peak; for an unweighted sinc the first nulls sit at about ±1.13 IRW, so it also takes in the start of the first sidelobes. A larger $\\alpha$ lowers the ISLR, and a smaller one counts part of the main lobe as sidelobe. The main-lobe markers on the Point target (interpolated chip) plot show the region; $\\alpha$ does not affect the IRW or the PSLR.",
        equation: "\\mathrm{ISLR} = 10\\log_{10}\\frac{P_{total} - P_{main}}{P_{main}}",
      },
    ],
  },
  phaseError: {
    summary:
      "A deliberate mismatch between the matched filter and the echo, to see how a wrong chirp rate degrades the compressed peak. The mismatch is a quadratic phase across the band, largest at the band edges.",
    fields: [
      {
        label: "Filter chirp-rate error $\\Delta K/K$ (%)",
        text: "Relative error of the chirp rate the matched filter assumes, $\\Delta K = (\\Delta K/K)\\,K$. It becomes the quadratic phase error at the band edge below, so $|\\mathrm{QPE}| = \\tfrac{\\pi}{4}\\,|\\Delta K/K|\\,\\mathrm{TBP}$: the same relative error hurts a high-TBP chirp more. The default 0.2 % gives QPE = 0.5π with the default chirp; 0 gives the ideal filter, and |QPE| is limited to 2π. As the QPE grows, the peak broadens, the sidelobes rise and the nulls fill in: compare the quality table, the Point target with phase error plot and the two sweeps against |QPE|.",
        equation: "\\mathrm{QPE} = \\pi\\,\\Delta K\\left(\\frac{T}{2}\\right)^{2}",
      },
    ],
  },
} satisfies Record<string, HelpContent>;

/** "?" help of the derived-value cards above the Signal plots. */
export const SIGNAL_DERIVED_HELP = {
  bandwidth: {
    summary:
      "Frequency span the chirp sweeps. It sets how narrow the compressed peak is (3 dB resolution card) and the sampling rate the signal needs (oversampling ratio card): a wider band separates closer targets.",
    equation: "B = |K|\\,T",
  },
  timeBandwidth: {
    summary:
      "Pulse duration times bandwidth. It is the compression ratio, how many times shorter the compressed peak is than the transmitted pulse, and the SNR gain of the matched filter.",
    equation: "\\mathrm{TBP} = B\\,T = |K|\\,T^{2}",
    fields: [
      {
        label: "POSP accurate / POSP approximate",
        text: "Whether the principle of stationary phase describes the spectrum well: accurate above 100, approximate at 100 or below. For a small TBP the true spectrum ripples at the band edges (compare the two curves of the Spectrum magnitude plot), and the analytic matched filter matches the echo less exactly.",
      },
    ],
  },
  oversampling: {
    summary:
      "Sampling rate over bandwidth. Above 1 the chirp band fits inside the sampled spectrum $[-f_s/2,\\, f_s/2]$ with a guard band; below 1 it folds over (aliases).",
    equation: "\\alpha_{os} = \\frac{f_s}{B} = \\frac{f_s}{|K|\\,T}",
    fields: [
      {
        label: "aliasing ($\\alpha_{os} < 1$)",
        text: "The band is wider than the sampling rate; the spectrum wraps around and the compressed peak degrades. Raise $f_s$ or lower $B$.",
      },
      {
        label: "tight ($1 \\le \\alpha_{os} < 1.1$)",
        text: "No aliasing, but almost no guard band at the band edges.",
      },
      {
        label: "typical ($1.1 \\le \\alpha_{os} \\le 1.4$)",
        text: "The usual SAR choice: a guard band for the anti-aliasing filter without much extra data.",
      },
      {
        label: "oversampled ($\\alpha_{os} > 1.4$)",
        text: "More samples than the band needs: more data and computing, no gain in resolution.",
      },
    ],
  },
  samples: {
    summary:
      "$N_p$ is the number of samples in the pulse, at most 16384 per request. $N_{\\mathrm{FFT}}$ is the FFT length of the point-target analysis: the smallest power of two of at least $2N_p$, so the echo and its compressed output fit without circular wrap-around.",
    equation: "N_p = \\operatorname{round}(T f_s), \\quad N_{\\mathrm{FFT}} = 2^{\\lceil \\log_2(2 N_p) \\rceil}",
  },
  resolution: {
    summary:
      "Width of the compressed peak 3 dB below its maximum, in time, for the rectangular window ($\\gamma_w = 1$). A weighting window widens it by $\\gamma_w$ (IRW broadening in the quality table). Multiply by $c/2$ for the slant-range resolution: 1 ns is about 0.15 m.",
    equation: "\\rho = \\frac{0.886}{B} = \\frac{0.886}{|K|\\,T}",
  },
} satisfies Record<string, HelpContent>;
