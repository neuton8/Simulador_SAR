# App shell (R-APP)

The chrome shared by every page: theme, navigation, help windows, plot style, PNG export and the system strip. The content of each workspace belongs to its own area.

## Requirements

### Look and feel

- **R-APP-01** THE SYSTEM SHALL use a dark theme only, with an ambient gradient background.
- **R-APP-02** THE SYSTEM SHALL draw navigation, parameter panels and cards as glass panels (`GlassPanel` over `@avenra/liquid-glass`).
- **R-APP-03** WHERE the browser supports `backdrop-filter: url()` THE SYSTEM SHALL render glass with refraction, and elsewhere with a blur and saturate fallback.
- **R-APP-04** THE SYSTEM SHALL load the glass library through a dynamic import inside an effect, so server-side rendering never touches the DOM.
- **R-APP-05** THE SYSTEM SHALL draw plot canvases and the 3D views as opaque dark surfaces, never glass.

### Plots

- **R-APP-06** THE SYSTEM SHALL draw dB magnitude rasters in viridis from 0 to -40 dB and phase and real-part rasters in gray.
- **R-APP-07** THE SYSTEM SHALL draw a colorbar beside every raster.
- **R-APP-08** THE SYSTEM SHALL label time axes in metres (slant range `R = c tau/2`, azimuth position `x = V_r eta`) and frequency axes in MHz or Hz.
- **R-APP-09** THE SYSTEM SHALL draw plots with custom Canvas and D3 code (axes, zoom, overlays).

### Navigation

- **R-APP-10** THE SYSTEM SHALL offer four workspaces in the order Signal, Antenna, Scene, Processing in a glass navigation pill.
- **R-APP-11** WHEN a workspace uses a part of the scenario that an earlier workspace designs THE SYSTEM SHALL show it read-only with a link back to the workspace that edits it.
- **R-APP-12** THE SYSTEM SHALL show a "Model" glass pill fixed at the top right of every page that opens `/model`.
- **R-APP-13** WHEN the user opens `/` THE SYSTEM SHALL redirect to `/signal`.

### Help windows

- **R-APP-14** WHEN the user presses a "?" button THE SYSTEM SHALL open a centred glass help window, titled after what it explains, in a modal dialog over the page dimmed to 40 %.
- **R-APP-15** WHEN the user clicks outside the help window, presses Escape or presses its close button THE SYSTEM SHALL close it.

### Save PNG

- **R-APP-16** THE SYSTEM SHALL show a download button on every Processing canvas card and on every plot card of the node details panel.
- **R-APP-17** WHEN the user presses a download button THE SYSTEM SHALL redraw the plot as it is shown (zoom included) as a light 1920 x 1200 px figure (white background, black framed axes, sans-serif, the raster's own colormap and colorbar, no title) and download it in the browser.
- **R-APP-18** THE SYSTEM SHALL name a saved figure `sar-sim_<block>_<component>[_zoom]_<YYYYMMDD-HHMMSS>.png`.
- **R-APP-19** THE SYSTEM SHALL write iTXt chunks into a saved figure with Title, Software, Creation Time, Description, `sar-sim:figure` (node, block, component, sample window) and `sar-sim:request` (the processing request JSON that produced it).
- **R-APP-20** WHEN the user saves a collapsed group card THE SYSTEM SHALL save the view of the group's last block.
- **R-APP-21** WHEN the user saves an analysis card THE SYSTEM SHALL save the chip, and on the details panel the chip and the azimuth and range cuts over their visible x range.

### System strip

- **R-APP-22** THE SYSTEM SHALL show a thin glass system strip fixed at the top of every page, above the navigation pill.
- **R-APP-23** THE SYSTEM SHALL start the strip with `local · <hostname>` when the API URL's host is localhost, 127.0.0.1 or ::1, and `server · <hostname>` otherwise.
- **R-APP-24** WHEN the user hovers the machine name THE SYSTEM SHALL show the API URL.
- **R-APP-25** THE SYSTEM SHALL show the API machine's RAM as free of total with a usage bar, and the memory of the API process and, while a job runs, of the background worker.
- **R-APP-26** THE SYSTEM SHALL list each GPU of the API machine with its name, integrated or discrete, and VRAM used/total and utilization when the driver reports them.
- **R-APP-27** IF a GPU is integrated THEN THE SYSTEM SHALL label it "integrated, shares system RAM".
- **R-APP-28** IF the API machine shows no GPU THEN THE SYSTEM SHALL show "none visible".
- **R-APP-29** WHILE the tab is visible THE SYSTEM SHALL poll the system status every 5 s.

## Assumptions

- The simulator does not use the GPU; the strip's GPU list is information only.
- "Stepper" in old text means the Processing canvas, which replaced it.

Retired: none
