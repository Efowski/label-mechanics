import { AppRoutes } from "./routes/AppRoutes";
import { AuthProvider } from "./context/AuthContext";
import { ProtectedRoute } from "./routes/ProtectedRoute";
import "./styles/auth.css";

export default function App() {
  return (
    <AuthProvider>
      <ProtectedRoute>
        <AppRoutes />
      </ProtectedRoute>
    </AuthProvider>
  );
}
