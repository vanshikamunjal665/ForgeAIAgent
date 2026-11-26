import { BrowserRouter, HashRouter, Navigate, Route, Routes } from 'react-router-dom';
import { MarketingLayout } from './components/layout/MarketingLayout';
import { WorkspaceLayout } from './components/layout/WorkspaceLayout';
import { LandingPage } from './pages/LandingPage';
import { OverviewPage } from './pages/workspace/OverviewPage';
import { FactoryPage } from './pages/workspace/FactoryPage';
import { PlaygroundPage } from './pages/workspace/PlaygroundPage';
import { EvaluationPage } from './pages/workspace/EvaluationPage';
import { RunsPage } from './pages/workspace/RunsPage';
import { ArtifactsPage } from './pages/workspace/ArtifactsPage';
import { DemosPage } from './pages/workspace/DemosPage';
import { ConfigPage } from './pages/workspace/ConfigPage';
import { STATIC_MODE } from './lib/api';

// Static Spaces serve files directly and have no SPA rewrite rule. Hash URLs
// keep every page reachable from the single served index.html; local hosting
// keeps clean paths through FastAPI's SPA fallback.
export const AppRouter = STATIC_MODE ? HashRouter : BrowserRouter;

export function App() {
  return (
    <AppRouter>
      <Routes>
        <Route element={<MarketingLayout />}>
          <Route path="/" element={<LandingPage />} />
        </Route>
        <Route path="/app" element={<WorkspaceLayout />}>
          <Route index element={<OverviewPage />} />
          <Route path="factory" element={<FactoryPage />} />
          <Route path="playground" element={<PlaygroundPage />} />
          <Route path="evaluation" element={<EvaluationPage />} />
          <Route path="runs" element={<RunsPage />} />
          <Route path="artifacts" element={<ArtifactsPage />} />
          <Route path="demos" element={<DemosPage />} />
          <Route path="config" element={<ConfigPage />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AppRouter>
  );
}
