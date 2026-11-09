import * as d3 from "d3";

const formatExp = d3.format(".2~e");
const formatRaster = d3.format(".7~g");
const formatLine = d3.format(".4~g");

/** RasterPlot tick label: scientific below 1e-3 or from 1e7 (zero excluded). */
export function formatRasterTick(value: number): string {
  const magnitude = Math.abs(value);
  return magnitude !== 0 && (magnitude < 1e-3 || magnitude >= 1e7) ? formatExp(value) : formatRaster(value);
}

/** LinePlot tick label: scientific below 1e-3 or from 1e5 (zero excluded). */
export function formatLineTick(value: number): string {
  const magnitude = Math.abs(value);
  return magnitude !== 0 && (magnitude < 1e-3 || magnitude >= 1e5) ? formatExp(value) : formatLine(value);
}
