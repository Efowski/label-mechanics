import { AppRoutes } from "./routes/AppRoutes";
import { AuthProvider } from "./context/AuthContext";
import { LabelProvider } from "./context/LabelContext";
import { ProtectedRoute } from "./routes/ProtectedRoute";
import "./styles/auth.css";
import "./styles/labels.css";

export default function App() {
  return (
    <AuthProvider>
      <ProtectedRoute>
        <LabelProvider>
          <AppRoutes />
        </LabelProvider>
      </ProtectedRoute>
    </AuthProvider>
  );
}
