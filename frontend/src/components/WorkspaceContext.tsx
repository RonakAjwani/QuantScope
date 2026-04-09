'use client';

import { createContext, useContext, useState, useCallback, useEffect, type ReactNode } from 'react';

// ─── Layout Definitions (only 3 presets) ───
export type LayoutId = '1x1' | '2x1' | '2x2';

export interface LayoutDef {
  id: LayoutId;
  label: string;
  maxPanels: number;
  gridCols: string;
  gridRows: string;
}

export const LAYOUTS: LayoutDef[] = [
  { id: '1x1', label: 'Single', maxPanels: 1, gridCols: '1fr', gridRows: '1fr' },
  { id: '2x1', label: 'Split', maxPanels: 2, gridCols: '1fr 1fr', gridRows: '1fr' },
  { id: '2x2', label: 'Quad', maxPanels: 4, gridCols: '1fr 1fr', gridRows: '1fr 1fr' },
];

// ─── Panel State ───
export interface PanelState {
  id: string;
  ticker: string;
  period: string;
  chartView: 'candle' | 'line' | 'area';
}

interface WorkspaceState {
  layout: LayoutDef;
  panels: PanelState[];
  activePanel: string;
  setLayout: (id: LayoutId) => void;
  addPanel: (ticker: string) => void;
  removePanel: (id: string) => void;
  setActivePanel: (id: string) => void;
  updatePanel: (id: string, updates: Partial<PanelState>) => void;
}

const WorkspaceCtx = createContext<WorkspaceState | null>(null);

export const useWorkspace = () => {
  const ctx = useContext(WorkspaceCtx);
  if (!ctx) throw new Error('useWorkspace must be inside WorkspaceProvider');
  return ctx;
};

let panelCounter = 0;
const newPanelId = () => `panel-${++panelCounter}`;

const LS_LAYOUT_KEY = 'qs_workspace_layout';
const LS_PANELS_KEY = 'qs_workspace_panels';

function loadFromStorage(): { layout: LayoutDef; panels: PanelState[] } {
  try {
    const layoutId = localStorage.getItem(LS_LAYOUT_KEY) as LayoutId | null;
    const layout = LAYOUTS.find(l => l.id === layoutId) ?? LAYOUTS[0];

    const rawPanels = localStorage.getItem(LS_PANELS_KEY);
    const panels: PanelState[] = rawPanels
      ? (JSON.parse(rawPanels) as PanelState[]).map(p => ({
          ...p,
          id: newPanelId(), // regenerate IDs to avoid counter conflict
        }))
      : [];

    // Clamp panels to layout max
    return { layout, panels: panels.slice(0, layout.maxPanels) };
  } catch {
    return { layout: LAYOUTS[0], panels: [] };
  }
}

export function WorkspaceProvider({ children }: { children: ReactNode }) {
  const initial = loadFromStorage();
  const [layout, setLayoutState] = useState<LayoutDef>(initial.layout);
  const [panels, setPanels] = useState<PanelState[]>(initial.panels);
  const [activePanel, setActivePanel] = useState(initial.panels[0]?.id ?? '');

  // Persist layout changes
  useEffect(() => {
    try { localStorage.setItem(LS_LAYOUT_KEY, layout.id); } catch { /* ignore */ }
  }, [layout.id]);

  // Persist panel changes
  useEffect(() => {
    try {
      localStorage.setItem(LS_PANELS_KEY, JSON.stringify(panels));
    } catch { /* ignore */ }
  }, [panels]);

  const setLayout = useCallback((id: LayoutId) => {
    const def = LAYOUTS.find(l => l.id === id);
    if (def) setLayoutState(def);
  }, []);

  const addPanel = useCallback((ticker: string) => {
    setPanels(prev => {
      if (prev.length >= layout.maxPanels) return prev;
      const newPanel: PanelState = { id: newPanelId(), ticker, period: '1y', chartView: 'candle' };
      setActivePanel(newPanel.id);
      return [...prev, newPanel];
    });
  }, [layout.maxPanels]);

  const removePanel = useCallback((id: string) => {
    setPanels(prev => prev.filter(p => p.id !== id));
    setActivePanel(prev => {
      const remaining = panels.filter(p => p.id !== prev);
      return remaining.length > 0 ? remaining[0].id : '';
    });
  }, [panels]);

  const updatePanel = useCallback((id: string, updates: Partial<PanelState>) => {
    setPanels(prev => prev.map(p => p.id === id ? { ...p, ...updates } : p));
  }, []);

  return (
    <WorkspaceCtx.Provider value={{ layout, panels, activePanel, setLayout, addPanel, removePanel, setActivePanel, updatePanel }}>
      {children}
    </WorkspaceCtx.Provider>
  );
}
