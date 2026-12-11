import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { AuthProvider, getHomeRouteForRole, useAuth } from "./context/AuthContext";
import { AdminDashboard } from "./pages/AdminDashboard";
import { CaseDetails } from "./pages/CaseDetails";
import { Chat } from "./pages/Chat";
import { CoordinatorDashboard } from "./pages/CoordinatorDashboard";
import { DepartmentDashboard } from "./pages/DepartmentDashboard";
import { Login } from "./pages/Login";
import { MyCases } from "./pages/MyCases";
import { SignUp } from "./pages/SignUp";
import { StudentDashboard } from "./pages/StudentDashboard";

function RootRedirect() {
  const { user, loading, isAuthenticated } = useAuth();
  if (loading) return null;
  if (!isAuthenticated || !user) return <Navigate to="/login" replace />;
  return <Navigate to={getHomeRouteForRole(user.role)} replace />;
}

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          {/* Separated Login Entry Points + Public Student Registration Only */}
          <Route path="/login" element={<Login portalRole="STUDENT" />} />
          <Route path="/login/student" element={<Login portalRole="STUDENT" />} />
          <Route path="/login/staff" element={<Login portalRole="DEPARTMENT_STAFF" />} />
          <Route path="/login/admin" element={<Login portalRole="ADMIN" />} />
          <Route path="/signup" element={<SignUp />} />
          <Route path="/" element={<RootRedirect />} />

          {/* Student Routes */}
          <Route element={<ProtectedRoute allowedRoles={["STUDENT"]} />}>
            <Route path="/student/dashboard" element={<StudentDashboard />} />
            <Route path="/student/chat" element={<Chat />} />
            <Route path="/student/cases" element={<MyCases />} />
          </Route>

          {/* Department Staff & Admin Department View */}
          <Route
            element={
              <ProtectedRoute allowedRoles={["DEPARTMENT_STAFF", "ADMIN"]} />
            }
          >
            <Route path="/department/dashboard" element={<DepartmentDashboard />} />
          </Route>

          {/* Admin Routes */}
          <Route element={<ProtectedRoute allowedRoles={["ADMIN"]} />}>
            <Route path="/admin/dashboard" element={<AdminDashboard />} />
            <Route path="/admin/cases" element={<CoordinatorDashboard />} />
          </Route>

          {/* Shared Authorized Case Details Route */}
          <Route element={<ProtectedRoute />}>
            <Route path="/cases/:caseReference" element={<CaseDetails />} />
          </Route>

          <Route path="*" element={<RootRedirect />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
