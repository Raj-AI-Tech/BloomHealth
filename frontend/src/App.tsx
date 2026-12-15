import { Suspense, lazy } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import AppShell from './layouts/AppShell';
import { LoadingState } from './components/common/UIPrimitives';

const OverviewPage = lazy(() => import('./pages/OverviewPage'));
const ForecastsPage = lazy(() => import('./pages/ForecastsPage'));
const BedsPage = lazy(() => import('./pages/BedsPage'));
const StaffPage = lazy(() => import('./pages/StaffPage'));
const InventoryPage = lazy(() => import('./pages/InventoryPage'));
const OptimizationPage = lazy(() => import('./pages/OptimizationPage'));
const SimulatorPage = lazy(() => import('./pages/SimulatorPage'));
const AlertsPage = lazy(() => import('./pages/AlertsPage'));
const ReportsPage = lazy(() => import('./pages/ReportsPage'));
const SettingsPage = lazy(() => import('./pages/SettingsPage'));

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Suspense fallback={<LoadingState message="Loading module..." />}>
          <Routes>
            <Route path="/" element={<AppShell />}>
              <Route index element={<OverviewPage />} />
              <Route path="forecasts" element={<ForecastsPage />} />
              <Route path="beds" element={<BedsPage />} />
              <Route path="staff" element={<StaffPage />} />
              <Route path="inventory" element={<InventoryPage />} />
              <Route path="optimization" element={<OptimizationPage />} />
              <Route path="simulator" element={<SimulatorPage />} />
              <Route path="alerts" element={<AlertsPage />} />
              <Route path="reports" element={<ReportsPage />} />
              <Route path="settings" element={<SettingsPage />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </Suspense>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
