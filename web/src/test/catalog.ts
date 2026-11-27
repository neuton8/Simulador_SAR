import type { ProcessingCatalog } from "@/lib/api/CatalogProvider";
import type { BlockOut, DomainsOut, PipelineOut } from "@/lib/api/client";
import { RDA_BLOCKS, RDA_SQUINT_BLOCKS } from "@/lib/processing/graph";

const T = "time" as const;
const F = "frequency" as const;
const G = "ground" as const;

function d(range: DomainsOut["range"], azimuth: DomainsOut["azimuth"]): DomainsOut {
  return { range, azimuth };
}

/** Title, accepts and produces of each block as GET /catalog served them on 2026-11-09. */
const BLOCKS: Record<string, [title: string, accepts: DomainsOut | null, produces: DomainsOut]> = {
  raw_data: ["Raw data", null, d(T, T)],
  range_fft: ["Range FFT", d(T, null), d(F, null)],
  range_ifft: ["Range IFFT", d(F, null), d(T, null)],
  azimuth_fft: ["Azimuth FFT", d(null, T), d(null, F)],
  azimuth_ifft: ["Azimuth IFFT", d(null, F), d(null, T)],
  range_compression: ["Range matched filter", d(F, null), d(null, null)],
  range_correlation: ["Range correlation", d(T, null), d(null, null)],
  squint_correction: ["Squint correction", d(F, T), d(null, null)],
  rcmc: ["RCMC", d(T, F), d(null, null)],
  azimuth_compression: ["Azimuth matched filter", d(T, F), d(null, null)],
  azimuth_correlation: ["Azimuth correlation", d(T, T), d(null, null)],
  backprojection: ["Back-projection", d(T, T), d(null, null)],
  point_target_analysis_2d: ["Point-target analysis", d(T, T), d(null, null)],
};

/** A processing catalog with the API's block domains and the rda / rda_squint / backprojection pipelines; `without` leaves those blocks out. */
export function testCatalog(without: readonly string[] = []): ProcessingCatalog {
  const blocks = new Map<string, BlockOut>();
  for (const [name, [title, accepts, produces]] of Object.entries(BLOCKS)) {
    if (without.includes(name)) continue;
    blocks.set(name, {
      name,
      title,
      accepts,
      produces,
      accepts_ground: name === "point_target_analysis_2d",
      produces_when: name === "backprojection" ? { param: "grid", value: "ground", produces: d(G, G) } : null,
      category: "processing",
      stage: name,
      scenario: [],
      sink: name === "point_target_analysis_2d",
    });
  }
  const pipelines = new Map<string, PipelineOut>([
    ["rda", { name: "rda", title: "Range-Doppler algorithm", blocks: [...RDA_BLOCKS], accepts: d(T, T), produces: d(T, T), summary: "" }],
    ["rda_squint", { name: "rda_squint", title: "Squinted RDA", blocks: [...RDA_SQUINT_BLOCKS], accepts: d(T, T), produces: d(T, T), summary: "" }],
    ["backprojection", { name: "backprojection", title: "Back-projection", blocks: ["range_correlation", "backprojection"], accepts: d(T, T), produces: d(T, T), summary: "" }],
  ]);
  return { blocks, pipelines };
}
