"use client";

import { useState, type ReactNode } from "react";
import { GlassDialog } from "@/components/glass/GlassDialog";
import { GlassPanel } from "@/components/glass/GlassPanel";
import type { ModelNodeOut, PrimitiveOut, StageOut } from "@/lib/api/client";
import { auditCode, commitLines, DOCS_COMMAND, importLines, localDate, reviewEntry } from "@/lib/model/audit";
import { arrayArguments, isTryable } from "@/lib/model/tryEquation";
import { CodeBlock } from "./CodeBlock";

function Step({ n, title, children }: { n: number; title: string; children: ReactNode }) {
  return (
    <li className="space-y-1.5">
      <h3 className="font-semibold">
        {n}. {title}
      </h3>
      {children}
    </li>
  );
}

function Text({ children }: { children: ReactNode }) {
  return <p className="leading-relaxed text-[var(--color-muted)]">{children}</p>;
}

/** A "How to audit" pill that opens the ten manual audit steps, filled in for the selected node. */
export function AuditGuide({
  node,
  catalog,
  stages,
}: {
  node: ModelNodeOut | undefined;
  catalog: Map<string, PrimitiveOut> | null;
  stages: Map<string, StageOut> | null;
}) {
  const [open, setOpen] = useState(false);
  const kind = node?.kind;
  const id = node?.id ?? "<node id>";
  const title = node?.title ?? "<node title>";
  const primitive = node?.kind === "primitive" && node.primitive ? catalog?.get(node.primitive) : undefined;
  const code = auditCode(node, catalog, stages);
  const date = localDate();

  return (
    <>
      <GlassPanel radius={999} className="px-1.5 py-1">
        <button
          type="button"
          aria-haspopup="dialog"
          onClick={() => setOpen(true)}
          className="block rounded-full px-3 py-1 text-xs font-medium text-[var(--color-muted)] transition-colors hover:text-white"
        >
          How to audit
        </button>
      </GlassPanel>
      <GlassDialog open={open} onClose={() => setOpen(false)} title="How to audit an equation" widthClass="w-[40rem]">
        <div className="space-y-4 text-xs">
          <p className="leading-relaxed text-[var(--color-muted)]">
            The review dot audits the equation itself (its formula, its code and its wiring), not the values you set.
            Audit by hand, then record the result in the repository.{" "}
            {node ? `Filled in for ${title} (${id}).` : "Select a node to fill in its id, code and entry."}
          </p>
          <ol className="space-y-4">
            <Step n={1} title="Pick a node">
              <Text>
                Follow the Story chapters in order, or in Explore set Review to Unreviewed to list what is left. Click
                the node to open its details.
              </Text>
            </Step>
            <Step n={2} title="Read what it claims">
              <Text>
                {kind === "input"
                  ? "Its symbol, unit and description, and the workspace control that sets it (Set in …)."
                  : "Its role, equation and symbol legend, its notes (assumptions and constraints) and its Source reference."}
              </Text>
            </Step>
            <Step n={3} title="Check the theory">
              <Text>
                {kind === "input"
                  ? "Check that the symbol and unit match the theory and that the description says what the control really sets."
                  : "Find the equation in the cited source, or derive it. Check signs, factors of 2 and π, one-way versus two-way paths, the unit of every symbol, and that the notes' assumptions hold where the node is used."}
              </Text>
            </Step>
            <Step n={4} title="Check the code">
              <Text>Open the code (in VS Code: Ctrl+P, paste).</Text>
              <CodeBlock code={code?.source ?? "<file:line>"} />
              {kind === "primitive" && (
                <Text>The function computes the equation its decorator declares: same formula, SI units, same conventions.</Text>
              )}
              {kind === "step" && <Text>The stage function computes this step&apos;s equation.</Text>}
              {kind === "input" && <Text>The stage declares this Param with this symbol and unit.</Text>}
            </Step>
            <Step n={5} title="Check the wiring">
              <Text>
                In the details panel, Inputs and Outputs: the equation uses exactly the quantities on its incoming
                edges, and its outgoing edges carry what it produces.
              </Text>
            </Step>
            <Step n={6} title="Check the numbers (optional)">
              {primitive && isTryable(primitive) ? (
                <Text>
                  Click Try equation under the equation in the details panel. Type a case whose answer you know in closed
                  form and put that answer in Expected.
                </Text>
              ) : code ? (
                <>
                  <Text>
                    {primitive
                      ? `It needs array inputs (${arrayArguments(primitive).join(", ")}), so try it in Python:`
                      : "Run its stage in Python:"}
                  </Text>
                  <CodeBlock code={importLines(code)} />
                </>
              ) : (
                <Text>Use Try equation for primitives that take numbers, or Python for the others.</Text>
              )}
            </Step>
            <Step n={7} title="Record the result">
              <Text>
                Add this entry to REVIEWS in api/src/sar_sim/model/review.py (replace the node&apos;s entry if it has
                one). Use &quot;ok&quot; when everything matched. Use &quot;issue&quot; when something is wrong, and say
                in the note what and where; fixing it is a plan of its own. Inline math goes between $ signs with
                doubled backslashes (\\pi).
              </Text>
              <CodeBlock code={reviewEntry(id, date)} />
            </Step>
            <Step n={8} title="Regenerate the docs and test">
              <CodeBlock code={DOCS_COMMAND} />
              <Text>tests/model fails on an unknown node id, a missing or bad date, or a stale docs/MODEL.md.</Text>
            </Step>
            <Step n={9} title="See it">
              <Text>
                Reload /model: the dot turns teal (ok) or rose (issue). Under ./dev.sh the API reloads on save; the page
                reads the catalog once per load.
              </Text>
            </Step>
            <Step n={10} title="Commit">
              <CodeBlock code={commitLines(title)} />
            </Step>
          </ol>
        </div>
      </GlassDialog>
    </>
  );
}
