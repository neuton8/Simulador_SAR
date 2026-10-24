import { createContext } from "react";

/** Actions the canvas gives to its nodes (a node cannot call the graph directly). */
export const CanvasActions = createContext<{ toggleGroup: (id: string) => void } | null>(null);
