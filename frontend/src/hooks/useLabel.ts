import { useContext } from "react";
import { LabelContext } from "../context/LabelContext";

export function useLabel() {
  const context = useContext(LabelContext);
  if (!context) throw new Error("useLabel requires LabelProvider");
  return context;
}
