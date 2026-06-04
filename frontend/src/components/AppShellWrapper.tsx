'use client';

import { usePathname } from 'next/navigation';
import AppShell from './AppShell';
import ErrorBoundary from './ErrorBoundary';

/**
 * Conditionally wraps children in AppShell for app routes.
 * The landing page (/) renders without sidebar/topbar chrome.
 */
export default function AppShellWrapper({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const isLanding = pathname === '/';

  if (isLanding) {
    return <ErrorBoundary>{children}</ErrorBoundary>;
  }

  return (
    <ErrorBoundary>
      <AppShell>{children}</AppShell>
    </ErrorBoundary>
  );
}
