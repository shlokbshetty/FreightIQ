import { lazy, Suspense } from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import Layout from './components/Layout/Layout';
import StatePanel from './components/common/StatePanel';

const CommandCenter = lazy(() => import('./pages/CommandCenter'));
const MapPage = lazy(() => import('./pages/Map'));
const Evaluate = lazy(() => import('./pages/Evaluate'));
const Forecast = lazy(() => import('./pages/Forecast'));
const Matcher = lazy(() => import('./pages/Matcher'));
const ContractComparison = lazy(() => import('./pages/ContractComparison'));
const MarketTiming = lazy(() => import('./pages/MarketTiming'));
const IdlePlanner = lazy(() => import('./pages/IdlePlanner'));
const RiskAlerts = lazy(() => import('./pages/RiskAlerts'));
const VoyageEditor = lazy(() => import('./pages/VoyageEditor'));

function RouteLoader() {
  return (
    <div style={{ padding: '1.25rem' }}>
      <StatePanel variant="loading" title="Loading workspace view" />
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Suspense fallback={<RouteLoader />}>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<CommandCenter />} />
            <Route path="/map" element={<MapPage />} />
            <Route path="/evaluate" element={<Evaluate />} />
            <Route path="/forecast" element={<Forecast />} />
            <Route path="/matcher" element={<Matcher />} />
            <Route path="/contracts" element={<ContractComparison />} />
            <Route path="/timing" element={<MarketTiming />} />
            <Route path="/idle" element={<IdlePlanner />} />
            <Route path="/risk" element={<RiskAlerts />} />
            <Route path="/voyage-editor" element={<VoyageEditor />} />
          </Route>
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}
