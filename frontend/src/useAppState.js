import { useContext } from "react";
import AppState from "./state-context";

export const useAppState = () => useContext(AppState);
