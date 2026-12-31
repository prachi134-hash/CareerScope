import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import Dashboard from "./pages/Dashboard";
import HowItWorks from "./pages/HowItWorks";
import ResumeAnalysis from "./pages/ResumeAnalysis";
import { AppStateProvider } from "./state";

export default function App() {
  return (
    <AppStateProvider>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Dashboard />} />
          <Route path="resume" element={<ResumeAnalysis />} />
          <Route path="how-it-works" element={<HowItWorks />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </AppStateProvider>
  );
}
