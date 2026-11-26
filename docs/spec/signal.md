# Signal (R-SIG)

The Signal workspace: the design of the transmitted chirp, its derived values and spectrum, and the range compression of one pulse with its matched filter. The measurement of the compressed pulse (IRW, PSLR, ISLR, phase error) belongs to the point-target analysis area (R-PTA).

## Requirements

### Workspace and inputs

- **R-SIG-01** THE SYSTEM SHALL offer the Signal workspace with the sidebar sections Pulse, Compression, Point-target analysis and Phase error, in this order.
- **R-SIG-02** THE SYSTEM SHALL take in the Pulse section the pulse duration T (µs), the signed chirp rate K (MHz/µs, negative for a down-chirp) and the sampling rate f_s (MHz), and send them to the API in s, Hz/s and Hz.
- **R-SIG-03** THE SYSTEM SHALL take in the Compression section the matched-filter design (`replica` or `analytic`), the matched-filter window (rectangular, Kaiser, Hamming, Hann or Taylor) and the target delay (ns).
- **R-SIG-04** WHERE the matched-filter window is Kaiser THE SYSTEM SHALL show the roll-off field β of the window.
- **R-SIG-05** WHERE the matched-filter window is Taylor THE SYSTEM SHALL show the fields n̄ and sidelobe level (dB) of the window.
- **R-SIG-06** THE SYSTEM SHALL take in the Point-target analysis section the chip size (samples), the upsampling factor and the main-lobe width α (multiple of the IRW).
- **R-SIG-07** THE SYSTEM SHALL take in the Phase error section the matched-filter chirp-rate error ΔK/K (%) and send ΔK = (ΔK/K) K in Hz/s.
- **R-SIG-08** THE SYSTEM SHALL apply the matched-filter window on reception only, leaving the transmitted pulse and the echo unweighted.
- **R-SIG-09** THE SYSTEM SHALL start the Signal form with T = 10 µs, K = 10 MHz/µs, f_s = 120 MHz, replica design, Kaiser window with β = 2.5, Taylor n̄ = 4 and sidelobe level 30 dB, target delay 0 ns, chip size 32, upsampling factor 16, α = 2.8 and ΔK/K = 0.2 %.
- **R-SIG-10** THE SYSTEM SHALL offer the chip size as 16, 32, 64 or 128 samples and the upsampling factor as 8, 16 or 32.
- **R-SIG-11** IF a Signal stage request has β outside 0 to 20, n̄ outside 1 to 20, a Taylor sidelobe level outside (0, 120] dB or an unknown window THEN THE SYSTEM SHALL return 422.
- **R-SIG-12** IF a Signal request fails THEN THE SYSTEM SHALL keep showing the last valid result with the error text, and show "Updating…" while a request is in flight.

### Derived values

- **R-SIG-13** THE SYSTEM SHALL return the bandwidth B of docs/theory/chirp-compression.md eq. (10) from `signal_design` and show it in a card in MHz.
- **R-SIG-14** THE SYSTEM SHALL return the time-bandwidth product of docs/theory/chirp-compression.md eq. (11) from `signal_design` and show it in a card.
- **R-SIG-15** THE SYSTEM SHALL badge the time-bandwidth product "POSP accurate" above 100 and "POSP approximate" at 100 or below.
- **R-SIG-16** THE SYSTEM SHALL return the oversampling ratio of docs/theory/chirp-compression.md eq. (12) from `signal_design` and show it in a card.
- **R-SIG-17** THE SYSTEM SHALL badge the oversampling ratio "aliasing" below 1, "tight" from 1 to below 1.1, "typical" from 1.1 to 1.4 and "oversampled" above 1.4.
- **R-SIG-18** THE SYSTEM SHALL return the number of pulse samples N_p of docs/theory/chirp-compression.md eq. (13) from `signal_design` and show it in a card.
- **R-SIG-19** THE SYSTEM SHALL show beside N_p the FFT length N_FFT of docs/theory/chirp-compression.md eq. (14), returned by `point_target_analysis`.
- **R-SIG-20** THE SYSTEM SHALL return the rectangular 3 dB resolution of docs/theory/chirp-compression.md eq. (15) from `signal_design` and show it in a card in ns.

### Signal design stage

- **R-SIG-21** THE SYSTEM SHALL serve `POST /stages/signal_design`, which takes the chirp group (pulse duration, chirp rate, sampling rate) and the window settings (window, Kaiser β, Taylor n̄, Taylor sidelobe level).
- **R-SIG-22** THE SYSTEM SHALL return the complex chirp of docs/theory/chirp-compression.md eq. (6), as real and imaginary parts, on N_p samples.
- **R-SIG-23** THE SYSTEM SHALL return the chirp phase of docs/theory/chirp-compression.md eq. (7).
- **R-SIG-24** THE SYSTEM SHALL return the instantaneous frequency of docs/theory/chirp-compression.md eq. (8).
- **R-SIG-25** THE SYSTEM SHALL return the matched-filter window w(t) evaluated on the time axis, zero outside the mask of docs/theory/chirp-compression.md eq. (1).
- **R-SIG-26** THE SYSTEM SHALL return the DFT spectrum of the chirp, scaled as the continuous transform of docs/theory/chirp-compression.md eq. (4).
- **R-SIG-27** THE SYSTEM SHALL return the principle-of-stationary-phase spectrum of docs/theory/chirp-compression.md eq. (9) beside the DFT spectrum.

### Matched filter and compression

- **R-SIG-28** WHERE the matched-filter design is `replica` THE SYSTEM SHALL build the filter from the centred replica of the chirp weighted by the window over the pulse duration T, by docs/theory/chirp-compression.md eq. (16).
- **R-SIG-29** WHERE the matched-filter design is `replica` THE SYSTEM SHALL register the target at its delay and give the compressed peak a phase of 0 rad.
- **R-SIG-30** WHERE the matched-filter design is `analytic` THE SYSTEM SHALL build the filter in frequency with the window over the bandwidth |K|T, by docs/theory/chirp-compression.md eq. (17).
- **R-SIG-31** WHERE the matched-filter design is `analytic` THE SYSTEM SHALL give the compressed peak a phase of +π/4 sgn(K) rad, because the stationary-phase constant is not in the filter.
- **R-SIG-32** THE SYSTEM SHALL compress the echo by multiplying its spectrum by the matched filter and transforming back, by docs/theory/chirp-compression.md eq. (18).
- **R-SIG-33** WHERE the matched-filter design is `replica` and the window is rectangular THE SYSTEM SHALL give the compressed peak a magnitude of T (s), the continuous convolution, by docs/theory/chirp-compression.md eq. (18).

### Numerical conventions

- **R-SIG-34** THE SYSTEM SHALL gate every window and the chirp with the mask (x >= -L/2) & (x < L/2) of docs/theory/chirp-compression.md eq. (1).
- **R-SIG-35** THE SYSTEM SHALL centre every time axis on index floor(N/2) by docs/theory/chirp-compression.md eq. (2).
- **R-SIG-36** THE SYSTEM SHALL centre every frequency axis on index floor(N/2) by docs/theory/chirp-compression.md eq. (3) and store spectra in fftshift order.
- **R-SIG-37** THE SYSTEM SHALL scale the forward Fourier transform by 1/f_s as in docs/theory/chirp-compression.md eq. (4).
- **R-SIG-38** THE SYSTEM SHALL scale the inverse Fourier transform by f_s as in docs/theory/chirp-compression.md eq. (5).

### Plots

- **R-SIG-39** THE SYSTEM SHALL plot, in this order, the chirp (real and imaginary parts), the phase, the instantaneous frequency, the spectrum magnitude and the spectrum phase of the transmitted pulse, then the matched-filter window w(t) captioned "Applied on reception; the echo is unweighted", the compressed pulse and the point-target chip.
- **R-SIG-40** THE SYSTEM SHALL plot after the point-target chip the chip with the phase error against the ideal chip, the IRW broadening against |QPE| and the PSLR and ISLR against |QPE|, and show an "Image quality parameters" table of IRW, PSLR, ISLR and IRW broadening for the ideal matched filter and with the phase error, with "—" for a value not measurable inside the chip.

### Help

- **R-SIG-41** THE SYSTEM SHALL show a "?" button on each parameter section (Pulse, Compression, Point-target analysis, Phase error) that opens a help window explaining what the section represents and does, with its default and the plot that shows its effect.
- **R-SIG-42** THE SYSTEM SHALL show a "?" button on each derived-value card that opens a help window explaining what the value represents and does, with its badge thresholds and the plot that shows its effect.
- **R-SIG-43** THE SYSTEM SHALL read the help text of the Signal workspace from static text in the web app, never from the API.

## Assumptions

- A positive K sweeps up and a negative K sweeps down; only |K| enters the bandwidth.
- The stationary-phase spectrum is accurate for a time-bandwidth product above 100.
- The matched-filter window of the Signal workspace is the default window of the range and azimuth compression blocks of the Processing canvas through their "Same as Signal" switch (R-PRC).

Retired: none
