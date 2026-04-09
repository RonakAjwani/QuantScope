'use client';

import { useState, createContext, useContext } from 'react';
import Topbar from './Topbar';
import Sidebar from './Sidebar';
import { WorkspaceProvider } from './WorkspaceContext';

interface AppState {
  ticker: string;
  setTicker: (t: string) => void;
  period: string;
  setPeriod: (p: string) => void;
}

export const AppContext = createContext<AppState>({
  ticker: '',
  setTicker: () => {},
  period: '1y',
  setPeriod: () => {},
});

export const useApp = () => useContext(AppContext);

export default function AppShell({ children }: { children: React.ReactNode }) {
  const [ticker, setTicker] = useState('');
  const [period, setPeriod] = useState('1y');
  const [theme, setTheme] = useState('light');

  const toggleTheme = () => {
    const next = theme === 'light' ? 'dark' : 'light';
    setTheme(next);
    document.documentElement.setAttribute('data-theme', next);
  };

  return (
    <AppContext.Provider value={{ ticker, setTicker, period, setPeriod }}>
      <WorkspaceProvider>
        <div className="app-shell">
          <Topbar onToggleTheme={toggleTheme} theme={theme} />
          <div className="main-layout">
            <Sidebar
              ticker={ticker}
              onTickerChange={setTicker}
              period={period}
              onPeriodChange={setPeriod}
            />
            <main className="main-content">
              {children}
            </main>
          </div>
        </div>
      </WorkspaceProvider>
    </AppContext.Provider>
  );
}
