
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes
} from "react-router-dom";

import Sidebar from "./components/Sidebar";
import Dashboard from "./pages/Dashboard";
import Upload from "./pages/Upload";
import Segments from "./pages/Segments";
import Forecast from "./pages/Forecast";
import Assistant from "./pages/Assistant";

import { DatasetProvider } from "./contexts/DatasetContext";





function Placeholder({ title }) {
  return (
    <div>
      <p className="text-xs uppercase tracking-[0.2em] text-platinum-muted">
        Workspace
      </p>

      <h1 className="mt-3 text-3xl font-semibold">
        {title}
      </h1>

      <div className="panel mt-8 p-8">
        <p className="text-sm text-platinum-muted">
          This section will be implemented in the next milestone.
        </p>
      </div>
    </div>
  );
}

function App() {
  return (
  <DatasetProvider>
    <BrowserRouter>
      <div className="min-h-screen bg-obsidian text-platinum-light">
        <Sidebar />

        <main className="min-h-screen p-5 lg:ml-64 lg:p-10">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/upload" element={<Upload />} />
            <Route path="/segments" element={<Segments />} />
            <Route path="/forecast" element={<Forecast />} />
            <Route path="/assistant" element={<Assistant />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  </DatasetProvider>
);
}

export default App;
