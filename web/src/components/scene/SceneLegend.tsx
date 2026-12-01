import { EquationButton } from "@/components/equation/EquationButton";
import { TONES } from "@/components/params/DerivedValues";
import { GROUPS, type ElementId, type SceneElement } from "./sceneElements";

interface SceneLegendProps {
  elements: SceneElement[];
  highlight: ElementId | null;
  onHighlight: (id: ElementId | null) => void;
}

/** Values and "?" equations of every element of the 3D view; hovering a row highlights it. */
export function SceneLegend({ elements, highlight, onHighlight }: SceneLegendProps) {
  return (
    <div className="space-y-4 p-4">
      {GROUPS.filter((group) => elements.some((element) => element.group === group)).map((group) => (
        <section key={group}>
          <h3 className="mb-1 text-[11px] font-semibold tracking-wider text-[var(--color-muted)] uppercase">
            {group}
          </h3>
          <ul className="space-y-0.5">
            {elements
              .filter((element) => element.group === group)
              .map((element) => {
                const active =
                  highlight !== null && (highlight === element.id || element.draws.includes(highlight));
                return (
                  <li
                    key={element.id}
                    tabIndex={0}
                    onMouseEnter={() => onHighlight(element.id)}
                    onMouseLeave={() => onHighlight(null)}
                    onFocus={() => onHighlight(element.id)}
                    onBlur={() => onHighlight(null)}
                    className={`flex items-center gap-2 rounded-lg px-2 py-1 text-xs outline-none ${
                      active ? "bg-white/8" : "hover:bg-white/5"
                    }`}
                  >
                    <span className="h-2.5 w-2.5 shrink-0 rounded-full" style={{ background: element.color }} />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-[var(--color-muted)]">{element.label}</span>
                      <span className="block font-medium tabular-nums">
                        {element.value}
                        {element.status && (
                          <span className={`ml-1.5 rounded-full px-1.5 py-px text-[10px] ${TONES[element.status.tone]}`}>
                            {element.status.text}
                          </span>
                        )}
                      </span>
                    </span>
                    <EquationButton primitives={element.primitives} title={element.label} />
                  </li>
                );
              })}
          </ul>
        </section>
      ))}
    </div>
  );
}
