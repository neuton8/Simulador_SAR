import { createContext } from "react";

/** Actions the canvas gives to its nodes (a node cannot call the page state directly). */
export const ModelActions = createContext<{
  toggleLane: (laneId: string) => void;
  selectNode: (id: string) => void;
} | null>(null);
