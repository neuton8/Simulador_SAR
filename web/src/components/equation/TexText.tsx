import { Tex } from "./Tex";

/** Text with inline LaTeX between `$` signs; the text comes from our own API catalog (trusted). */
export function TexText({ text }: { text: string }) {
  const parts = text.split(/\$([^$]+)\$/);
  return (
    <>
      {parts.map((part, index) =>
        // `split` with one capture group puts the math at the odd positions.
        index % 2 === 1 ? <Tex key={index} tex={part} /> : <span key={index}>{part}</span>,
      )}
    </>
  );
}
