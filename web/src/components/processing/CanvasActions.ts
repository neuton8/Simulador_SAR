import { createContext } from "react";

/** Actions the canvas gives to its nodes (a node cannot call the graph directly). */
export const CanvasActions = createContext<{
  toggleGroup: (id: string) => void;
  /** Saves the image a card shows (saveNodeImage). */
  saveImage: (flowId: string) => Promise<void>;
} | null>(null);
