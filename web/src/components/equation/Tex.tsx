import katex from "katex";

interface TexProps {
  tex: string;
  display?: boolean;
}

/** Renders LaTeX with KaTeX. The input comes from our own API catalog, so it is trusted. */
export function Tex({ tex, display = false }: TexProps) {
  const html = katex.renderToString(tex, { displayMode: display, throwOnError: false });
  return <span dangerouslySetInnerHTML={{ __html: html }} />;
}
