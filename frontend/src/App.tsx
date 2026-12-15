import { useEffect, useState } from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { api } from './api';
import { Layout } from './components/Layout';
import { Detect } from './pages/Detect';
import { Incidents } from './pages/Incidents';
import { ModelPerformance } from './pages/ModelPerformance';
import { Overview } from './pages/Overview';
import { SimulatedReplay } from './pages/SimulatedReplay';
import type { HealthResponse } from './types';

export function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getHealth()
      .then((res) => {
        setHealth(res);
        setHealthError(null);
      })
      .catch((e) => setHealthError(e.message));
  }, []);

  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout health={health} healthError={healthError} />}>
          <Route path="/" element={<Overview />} />
          <Route path="/detect" element={<Detect />} />
          <Route path="/replay" element={<SimulatedReplay />} />
          <Route path="/incidents" element={<Incidents />} />
          <Route path="/performance" element={<ModelPerformance />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
