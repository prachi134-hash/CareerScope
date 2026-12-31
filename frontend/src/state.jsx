import { useState } from "react";
import AppState from "./state-context";

export function AppStateProvider({ children }) {
  const [dashboardRole, setDashboardRole] = useState("");
  const [mode, setMode] = useState("role");
  const [role, setRole] = useState("");
  const [jd, setJd] = useState("");
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const value = {
    dashboardRole,
    setDashboardRole,
    resume: {
      mode, setMode,
      role, setRole,
      jd, setJd,
      file, setFile,
      loading, setLoading,
      error, setError,
      result, setResult,
    },
  };

  return (
    <AppState.Provider value={value}>
      {children}
    </AppState.Provider>
  );
}
