"use client";

import { createContext, useContext, useState } from "react";

export type WorkspaceMode = "diagnose" | "billing";
type WorkshopContextValue = { mode: WorkspaceMode; setMode: (mode: WorkspaceMode) => void };

const WorkshopContext = createContext<WorkshopContextValue | null>(null);

export function WorkshopProvider({ children }: { children: React.ReactNode }) {
  const [mode, setMode] = useState<WorkspaceMode>("diagnose");
  return <WorkshopContext.Provider value={{ mode, setMode }}>{children}</WorkshopContext.Provider>;
}

export function useWorkspaceMode() {
  const context = useContext(WorkshopContext);
  if (!context) throw new Error("useWorkspaceMode must be used inside WorkshopProvider");
  return context;
}
