import { createContext } from "react";

/** Actions the canvas gives to its lane nodes (a node cannot call the page state directly). */
export const ModelActions = createContext<{ toggleLane: (laneId: string) => void } | null>(null);
