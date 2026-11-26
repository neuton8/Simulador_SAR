# Link budget

Status: Draft

## Question
The power a point target returns to the receiver (radar equation), the thermal noise power in the receiver band, the signal-to-noise ratio of one pulse before compression, and the ideal signal-to-noise ratio of the focused target after range and azimuth compression. The inputs are the platform, antenna, chirp and hardware of the scenario (SI units; losses and noise figure in dB, gain in dBi). The project shows the numbers on the Scene workspace's Link budget card with the equations filled in, returns them per target with the raw data grid, and uses the noise power N to add receiver noise to the raw data.

## Notation
| Symbol | Meaning | Unit | Name in the code |
|---|---|---|---|
| $P_r$ | received power at the beam centre | W | `received_power` |
| $P_t$ | peak transmit power | W | `transmit_power` |
| $G$ | antenna gain, linear, same antenna on transmit and receive | 1 | `gain` (linear in the primitive, dBi in `LinkBudget.gain`) |
| $\lambda$ | wavelength | m | `wavelength` |
| $\sigma$ | radar cross section of the target | m^2 | `rcs` |
| $R$ | slant range | m | `slant_range` |
| $R_c$ | slant range at the beam-centre crossing, $R(\eta_c)$ | m | `beam_center_range` |
| $R_0$ | slant range at closest approach | m | `closest_range` |
| $\theta_{r,c}$ | squint angle at the beam centre | rad | `squint` |
| $L_s$ | system loss, linear, at least 1 (entered in dB) | 1 | `system_loss_factor` (`system_loss` in dB) |
| $L_{atm}$ | two-way atmospheric loss, linear, at least 1 | 1 | `atmospheric_loss_factor` |
| $\alpha$ | one-way specific attenuation of the medium | dB/m | `atmospheric_attenuation` |
| $D$ | aperture directivity | 1 | `aperture_directivity` (dBi) |
| $\eta_{az}\eta_{el}$ | product of the azimuth and elevation taper efficiencies | 1 | taper efficiency of `antenna_directivity` |
| $L_a$, $W_a$ | antenna length (azimuth) and height (elevation) | m | `antenna_length`, `antenna_height` |
| $T_{ant}$ | antenna noise temperature | K | `antenna_temperature` |
| $T_0$ | reference temperature, 290 K | K | `REFERENCE_TEMPERATURE` |
| $F$ | receiver noise figure, linear in the equations (entered in dB) | 1 | `noise_factor` (`noise_figure` in dB) |
| $T_{sys}$ | system noise temperature | K | `system_temperature` |
| $k$ | Boltzmann constant, 1.380649e-23 J/K | J/K | `BOLTZMANN` |
| $B$ | noise bandwidth, the chirp bandwidth $\lvert K\rvert T$ | Hz | `bandwidth` |
| $K$, $T$ | chirp rate and pulse duration | Hz/s, s | `chirp_rate`, `pulse_duration` |
| $N$ | thermal noise power in the band $B$ | W | `noise_power` |
| $\mathrm{SNR}_{in}$ | SNR of one pulse before compression | dB | `snr_in` |
| $BT$ | time-bandwidth product, the range compression gain | 1 | `time_bandwidth_product` |
| $T_a$ | target exposure time | s | `exposure_time` |
| $\mathrm{PRF}$ | pulse repetition frequency | Hz | `prf` |
| $N_a$ | pulses in the exposure time, the azimuth compression gain | 1 | `azimuth_samples` |
| $\mathrm{SNR}_{img}$ | ideal image SNR after both compressions | dB | `image_snr` |
| $w_{el}$ | two-way elevation weight of a target, $p_{el}^2$ | 1 | `elevation_weight` |
| $L_r$, $L_a$ | SNR losses of the range and azimuth windows against the ideal gain | dB | `range_snr_loss`, `azimuth_snr_loss` |
| $\mathrm{SNR}_{exp}$ | expected image SNR of the target | dB | none (formed in the web analysis card) |

## Equations
$$
P_r = \frac{P_t\,G^{2}\,\lambda^{2}\,\sigma}{(4\pi)^{3}\,R^{4}\,L_s\,L_{atm}} \tag{1}
$$

**In words**: Multiply the transmit power by the squared gain, the squared wavelength and the cross section, and divide by $(4\pi)^3$, by $R^4$ (spreading out and back) and by the system and atmospheric losses. It gives the power in W that the receiver sees from a target at the beam centre; without it the raw data have no physical scale. For the default X-band scene and $\sigma = 1$ m^2 it is $2.342298\times10^{-15}$ W, and ten times that for $\sigma = 10$ m^2.

Source: to be found.

$$
L_{atm} = 10^{2\alpha R/10} \tag{2}
$$

**In words**: The wave crosses the range twice, so the loss in dB is $2\alpha R$ and the linear factor is ten to that power over ten. It models a homogeneous atmosphere of one-way specific attenuation $\alpha$. In the default scene it is 1.196468, that is 0.7790 dB.

Source: to be found.

$$
G = D = \frac{4\pi\,\eta_{az}\eta_{el}\,L_a W_a}{\lambda^{2}} \tag{3}
$$

**In words**: The antenna gain is the directivity of its aperture, scaled by the taper efficiency (1 for the ideal aperture, lower for a tapered array). The same antenna transmits and receives, which is why equation (1) squares it. In the default scene $G = 2965.0731$, that is 34.7204 dBi.

Source: to be found.

$$
R_c = R(\eta_c) = \frac{R_0}{\cos\theta_{r,c}} \tag{4}
$$

**In words**: The reference target is seen at the centre of the beam when the line of sight is squinted by $\theta_{r,c}$, so its range is the closest-approach range divided by $\cos\theta_{r,c}$. This is the $R$ used in equations (1) and (2) for the budget. In the default scene $R_0 = 29\,957.443$ m and $R(\eta_c) = 29\,962.006$ m.

Source: to be found (code-derived; the old spec states only the worked values).

$$
T_{sys} = T_{ant} + T_0\,(F - 1) \tag{5}
$$

**In words**: The system noise temperature is the antenna temperature plus the noise the receiver adds, $T_0(F-1)$ with $T_0 = 290$ K and $F$ the linear noise figure. In the default scene ($T_{ant} = 290$ K, $F = 3$ dB) it is 578.6261 K.

Source: to be found.

$$
N = k\,T_{sys}\,B, \qquad B = \lvert K\rvert\,T \tag{6}
$$

**In words**: Thermal noise power is Boltzmann's constant times the system temperature times the band, and the band is the chirp bandwidth. It is the power the Raw data block gives every noise sample. In the default scene ($B = 100$ MHz) it is $7.988795\times10^{-13}$ W.

Source: to be found.

$$
\mathrm{SNR}_{in} = 10\log_{10}\frac{P_r}{N} \tag{7}
$$

**In words**: The signal-to-noise ratio of one pulse before any compression is the received power over the noise power in the band, in dB. In the default scene with $\sigma = 1$ m^2 it is -25.3284 dB, and -15.3284 dB with $\sigma = 10$ m^2.

Source: to be found.

$$
BT = \lvert K\rvert\,T^{2} \tag{8}
$$

**In words**: Range compression gains the time-bandwidth product of the chirp, the bandwidth times the pulse duration. In the default scene it is 1000, that is 30 dB.

Source: to be found.

$$
N_a = \left\lceil T_a\,\mathrm{PRF} \right\rceil \tag{9}
$$

**In words**: Azimuth compression gains the number of pulses that fall in the target's exposure time, the exposure time times the pulse repetition frequency rounded up. In the default scene $T_a = 3.38707$ s gives $N_a = 2033$, that is 33.0814 dB.

Source: to be found.

$$
\mathrm{SNR}_{img} = \mathrm{SNR}_{in} + 10\log_{10}BT + 10\log_{10}N_a \tag{10}
$$

**In words**: The ideal image SNR adds the range gain and the azimuth gain, in dB, to the SNR of one pulse. It assumes rectangular windows and no beam or window loss, so it is the best the processing can reach. In the default scene it is 37.7530 dB for $\sigma = 1$ m^2 and 47.7530 dB for $\sigma = 10$ m^2.

Source: to be found.

$$
P_{r,i} = P_r\big(R_{c,i}\big)\,w_{el,i}^{2} \tag{11}
$$

**In words**: The power of target $i$ is the radar equation at its own beam-centre range multiplied by the two-way elevation weight squared, because the weight scales the amplitude and the power scales with the amplitude squared. A target off the beam centre therefore has a lower SNR; at the beam centre the weight is 1 and the power is that of equation (1).

Source: to be found.

$$
\mathrm{SNR}_{exp} = \mathrm{SNR}_{img} + L_r + L_a \tag{12}
$$

**In words**: The Point-target analysis compares the measured image SNR with this expected value, the ideal SNR plus the SNR losses (in dB, negative) of the range and azimuth windows that the processing applied. A rectangular window on a flat envelope has a loss of 0 dB, so the expected value then equals the ideal one.

Source: to be found (the old spec cites its "Numerical conventions, Image SNR" section, not a paper).

## Assumptions
- The medium is homogeneous, so equation (2) overestimates satellite paths; it is to be revisited with the satellite scene (old spec). Applies to (2).
- The same antenna transmits and receives, and ohmic losses are in $L_s$ (old spec). Applies to (1) and (3).
- The reference target sits at the scene centre, at its beam-centre crossing (old spec, API stage). Applies to (4).
- Ideal image SNR: rectangular windows, no beam or window loss (old spec). Applies to (10).
- The data are in sqrt(W) at the receiver input, $|s|^2 = P_r$ over 1 ohm, with no receiver gain (old spec). Applies to (1) and (6).

## Choices
None recorded in the old spec.

## Edge cases
- (1): $P_t$, $G$, $\lambda$ and $\sigma$ must be finite and greater than 0, every range greater than 0, $L_s$ at least 1 and $L_{atm}$ at least 1 (code `ValueError` otherwise).
- (2): $\alpha$ must be finite and at least 0; $\alpha = 0$ gives $L_{atm} = 1$.
- (5): $T_{ant}$ and $F$ must be finite and at least 0 (in dB, so $F = 0$ dB gives $T_{sys} = T_{ant}$).
- (6), (7): the temperature, bandwidth, $P_r$ and $N$ must be greater than 0.
- (10): $\mathrm{SNR}_{in}$ must be finite, $BT$ greater than 0 and $N_a$ at least 1.

## Test-case candidates
| Quantity | Value | Conditions | Old spec line |
|---|---|---|---|
| $\lambda$ | 0.0318928 m | default airborne X-band, $\sigma = 1$ m^2 | 174 |
| $G$ | 2965.0731 (34.7204 dBi) | same | 174 |
| $R_0$ | 29 957.443 m | same | 174 |
| $R(\eta_c)$ | 29 962.006 m | same | 174 |
| $L_{atm}$ | 1.196468 (0.7790 dB) | same | 174 |
| $P_r$ | 2.342298e-15 W | same | 174 |
| $T_{sys}$ | 578.6261 K | same | 174 |
| $N$ | 7.988795e-13 W | same | 174 |
| $\mathrm{SNR}_{in}$ | -25.3284 dB | same | 174 |
| $BT$ | 1000 (30 dB) | same | 174 |
| $T_a$ | 3.38707 s | same | 174 |
| $N_a$ | 2033 (33.0814 dB) | same | 174 |
| $\mathrm{SNR}_{img}$ | 37.7530 dB | same | 174 |
| $P_r$ | 2.342298e-14 W | same with $\sigma = 10$ m^2 | 174 |
| $\mathrm{SNR}_{in}$ | -15.3284 dB | $\sigma = 10$ m^2 | 174 |
| $\mathrm{SNR}_{img}$ | 47.7530 dB | $\sigma = 10$ m^2 | 174 |
| amplitude at the beam centre $\sqrt{P_r}$ | 1.5304567e-7 sqrt(W) | $\sigma = 10$ m^2 | 174 |
| $\mathrm{SNR}_{img}$ | 27.36 dB | ERS-1/2 preset, 10 m^2 target | 180 |
| $\mathrm{SNR}_{img}$ | 29.69 dB | RADARSAT-1 preset, 10 m^2 target | 180 |
| $\mathrm{SNR}_{img}$ | 47.75 dB | default X-band preset, 10 m^2 target | 180 |
| $2\alpha R$ of the satellite presets | about 0.1 dB | ERS-1/2 and RADARSAT-1 effective $\alpha$; the homogeneous 0.013 dB/km would give 22 dB | 180 |
| IRW_a and PSLR_a after focusing | 0.512 m and -22.3 dB | X-band phased-array preset (Taylor -30 dB, 64 x 15 elements, PRF 750 Hz) | 179 |
| aperture oversampling | about 1.33 | same preset | 179 |
| range migration | about 58 range cells | drone preset | 179 |

## References
None cited by the old spec for these equations.
