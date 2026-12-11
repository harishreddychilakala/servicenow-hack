import { LogOut, ShieldCheck } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <header className="navbar">
      <div className="navbar-brand">
        <ShieldCheck size={22} color="#1d63dc" />
        <span>PS-1 Student Triage &amp; Routing (Testing UI)</span>
      </div>

      {user && (
        <div className="navbar-user">
          <span className="muted-text">
            <strong>{user.full_name}</strong> ({user.university_id})
          </span>
          <span className="badge badge-blue">{user.role}</span>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={handleLogout}
          >
            <LogOut size={15} />
            Logout
          </button>
        </div>
      )}
    </header>
  );
}
