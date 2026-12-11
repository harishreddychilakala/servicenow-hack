import { FormEvent, useCallback, useEffect, useState } from "react";
import {
  Building2,
  Eye,
  EyeOff,
  RefreshCw,
  ShieldCheck,
  UserCheck,
  UserPlus,
  UserX,
} from "lucide-react";
import { Link } from "react-router-dom";
import { ErrorMessage } from "../components/ErrorMessage";
import { Loading } from "../components/Loading";
import { useAuth } from "../context/AuthContext";
import { adminService, type RoutingRule } from "../services/adminService";
import { extractApiErrorMessage } from "../services/api";
import type { AdminReportSummary, User } from "../types/auth";
import type { Department } from "../types/department";

export function AdminDashboard() {
  const { user: currentAdmin } = useAuth();

  const [users, setUsers] = useState<User[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [routingRules, setRoutingRules] = useState<RoutingRule[]>([]);
  const [summary, setSummary] = useState<AdminReportSummary | null>(null);

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [createdStaffMsg, setCreatedStaffMsg] = useState<{
    message: string;
    tempPassword: string | null;
  } | null>(null);

  // Create Department Staff form
  const [fullName, setFullName] = useState("");
  const [loginId, setLoginId] = useState("");
  const [email, setEmail] = useState("");
  const [departmentCode, setDepartmentCode] = useState("");
  const [title, setTitle] = useState("");
  const [isLead, setIsLead] = useState(false);
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  const loadAdminData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [userList, deptList, ruleList, reportData] = await Promise.all([
        adminService.listUsers(),
        adminService.listDepartments(),
        adminService.listRoutingRules(),
        adminService.getReportSummary(),
      ]);
      setUsers(userList);
      setDepartments(deptList);
      setRoutingRules(ruleList);
      setSummary(reportData);
      if (!departmentCode && deptList.length > 0) {
        setDepartmentCode(deptList[0].code);
      }
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [departmentCode]);

  useEffect(() => {
    void loadAdminData();
  }, [loadAdminData]);

  const handleCreateStaff = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setCreatedStaffMsg(null);
    setSubmitting(true);
    try {
      const res = await adminService.createDepartmentStaff({
        full_name: fullName.trim(),
        login_id: loginId.trim(),
        email: email.trim().toLowerCase(),
        department_code: departmentCode,
        title: title.trim() || undefined,
        is_lead: isLead,
        password: password.trim() || undefined,
      });
      setCreatedStaffMsg({
        message: `Department Staff account created: ${res.user.full_name} (${res.user.university_id}) assigned to ${departmentCode}.`,
        tempPassword: res.generated_temporary_password,
      });
      setFullName("");
      setLoginId("");
      setEmail("");
      setTitle("");
      setIsLead(false);
      setPassword("");
      await loadAdminData();
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleToggleActivation = async (targetUser: User) => {
    setError(null);
    try {
      const updated = await adminService.updateUserActivation(
        targetUser.id,
        !targetUser.is_active
      );
      setUsers((prev) => prev.map((u) => (u.id === updated.id ? updated : u)));
    } catch (err) {
      setError(extractApiErrorMessage(err));
    }
  };

  const staffCount = users.filter((u) => u.role === "DEPARTMENT_STAFF").length;
  const studentCount = users.filter((u) => u.role === "STUDENT").length;

  return (
    <div>
      <div className="card">
        <div className="card-header" style={{ marginBottom: "0.4rem" }}>
          <div>
            <h1 style={{ marginBottom: "0.2rem", fontSize: "1.4rem" }}>
              <ShieldCheck size={22} style={{ verticalAlign: "middle", marginRight: "0.4rem" }} />
              Admin Portal &amp; Account Management
            </h1>
            <p className="muted-text" style={{ margin: 0 }}>
              Create and manage Department Staff accounts, monitor users, and oversee departments and routing rules.
            </p>
          </div>
          <div style={{ display: "flex", gap: "0.5rem" }}>
            <Link to="/admin/cases" className="btn btn-secondary btn-sm">
              All Support Cases
            </Link>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => void loadAdminData()}
            >
              <RefreshCw size={14} /> Refresh
            </button>
          </div>
        </div>
      </div>

      {summary && (
        <div className="grid-stats">
          <div className="stat-card">
            <div className="stat-label">Total Support Cases</div>
            <div className="stat-value">{summary.total_cases}</div>
          </div>
          <div className="stat-card">
            <div className="stat-label">Overdue Cases</div>
            <div className="stat-value">{summary.overdue_cases}</div>
          </div>
          <div className="stat-card">
            <div className="stat-label">Department Staff</div>
            <div className="stat-value">{staffCount}</div>
          </div>
          <div className="stat-card">
            <div className="stat-label">Registered Students</div>
            <div className="stat-value">{studentCount}</div>
          </div>
          <div className="stat-card">
            <div className="stat-label">Active Departments</div>
            <div className="stat-value">{departments.filter((d) => d.is_active).length}</div>
          </div>
        </div>
      )}

      <ErrorMessage message={error} />

      {createdStaffMsg && (
        <div className="alert-success">
          <div>
            <strong>{createdStaffMsg.message}</strong>
          </div>
          {createdStaffMsg.tempPassword && (
            <div style={{ marginTop: "0.35rem" }}>
              Generated Temporary Password (shown once — share securely with the staff member):{" "}
              <code className="mono" style={{ fontWeight: 700 }}>
                {createdStaffMsg.tempPassword}
              </code>
            </div>
          )}
        </div>
      )}

      {loading ? (
        <Loading label="Loading administrative records from Neon..." />
      ) : (
        <>
          <div className="grid-2">
            {/* Create Department Staff Form */}
            <section className="card">
              <h2 style={{ fontSize: "1.1rem", marginBottom: "0.75rem" }}>
                <UserPlus size={18} style={{ verticalAlign: "middle", marginRight: "0.35rem" }} />
                Create Department Staff Account
              </h2>
              <form onSubmit={handleCreateStaff}>
                <div className="form-group">
                  <label htmlFor="staffName" className="form-label">
                    Staff Full Name
                  </label>
                  <input
                    id="staffName"
                    type="text"
                    className="form-input"
                    placeholder="e.g. Dr. Maya Lin"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    required
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="staffLoginId" className="form-label">
                    Unique Login ID
                  </label>
                  <input
                    id="staffLoginId"
                    type="text"
                    className="form-input"
                    placeholder="e.g. STF-MH-02"
                    value={loginId}
                    onChange={(e) => setLoginId(e.target.value)}
                    required
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="staffEmail" className="form-label">
                    University Email
                  </label>
                  <input
                    id="staffEmail"
                    type="email"
                    className="form-input"
                    placeholder="staff.member@university.edu"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="staffDept" className="form-label">
                    Department Assignment
                  </label>
                  <select
                    id="staffDept"
                    className="form-select"
                    value={departmentCode}
                    onChange={(e) => setDepartmentCode(e.target.value)}
                    required
                  >
                    {departments
                      .filter((d) => d.is_active)
                      .map((d) => (
                        <option key={d.id} value={d.code}>
                          {d.name} ({d.code})
                        </option>
                      ))}
                  </select>
                </div>

                <div className="form-group">
                  <label htmlFor="staffTitle" className="form-label">
                    Role Title (Optional)
                  </label>
                  <input
                    id="staffTitle"
                    type="text"
                    className="form-input"
                    placeholder="e.g. Senior Counsellor"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="staffPassword" className="form-label">
                    Initial Password (Optional — leave blank to auto-generate)
                  </label>
                  <div className="password-input-wrap">
                    <input
                      id="staffPassword"
                      type={showPassword ? "text" : "password"}
                      className="form-input"
                      placeholder="Leave blank for secure random temporary password"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      minLength={8}
                      autoComplete="new-password"
                    />
                    <button
                      type="button"
                      className="password-toggle-btn"
                      aria-label={showPassword ? "Hide password" : "Show password"}
                      onClick={() => setShowPassword((prev) => !prev)}
                    >
                      {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                    </button>
                  </div>
                </div>

                <label
                  style={{
                    display: "inline-flex",
                    alignItems: "center",
                    gap: "0.45rem",
                    marginBottom: "0.9rem",
                  }}
                >
                  <input
                    type="checkbox"
                    checked={isLead}
                    onChange={(e) => setIsLead(e.target.checked)}
                  />
                  Department Lead
                </label>

                <div>
                  <button type="submit" className="btn" disabled={submitting}>
                    <UserPlus size={15} />
                    {submitting ? "Creating Staff Account..." : "Create Department Staff"}
                  </button>
                </div>
              </form>
            </section>

            {/* Departments & Routing Rules Overview */}
            <section className="card">
              <h2 style={{ fontSize: "1.1rem", marginBottom: "0.75rem" }}>
                <Building2 size={18} style={{ verticalAlign: "middle", marginRight: "0.35rem" }} />
                Configured Departments ({departments.length}) &amp; Routing Rules ({routingRules.length})
              </h2>
              <div className="table-wrap" style={{ marginBottom: "1rem" }}>
                <table className="table">
                  <thead>
                    <tr>
                      <th>Code</th>
                      <th>Name</th>
                      <th>Wait Time</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {departments.map((d) => (
                      <tr key={d.id}>
                        <td className="mono">{d.code}</td>
                        <td>{d.name}</td>
                        <td>{d.estimated_waiting_time}</td>
                        <td>
                          <span className={`badge ${d.is_active ? "badge-green" : "badge-gray"}`}>
                            {d.is_active ? "ACTIVE" : "INACTIVE"}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <h3 style={{ fontSize: "0.95rem", marginBottom: "0.5rem" }}>Active Routing Rules</h3>
              <div className="table-wrap">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Rule</th>
                      <th>Category</th>
                      <th>Priority</th>
                      <th>Min Urgency</th>
                    </tr>
                  </thead>
                  <tbody>
                    {routingRules.map((r) => (
                      <tr key={r.id}>
                        <td>{r.name}</td>
                        <td className="mono">{r.concern_category}</td>
                        <td>{r.priority}</td>
                        <td>{r.min_urgency}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          </div>

          {/* All Users Management Table */}
          <section className="card">
            <h2 style={{ fontSize: "1.1rem", marginBottom: "0.75rem" }}>
              Registered Users &amp; Staff Accounts ({users.length})
            </h2>
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Login ID</th>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Role</th>
                    <th>Department(s)</th>
                    <th>Status</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((u) => {
                    const isSelf = u.id === currentAdmin?.id;
                    return (
                      <tr key={u.id}>
                        <td className="mono">
                          <strong>{u.university_id}</strong>
                        </td>
                        <td>{u.full_name}</td>
                        <td>{u.email}</td>
                        <td>
                          <span className="badge badge-blue">{u.role}</span>
                        </td>
                        <td>
                          {u.departments.length === 0
                            ? "—"
                            : u.departments.map((d) => d.department_code).join(", ")}
                        </td>
                        <td>
                          <span className={`badge ${u.is_active ? "badge-green" : "badge-red"}`}>
                            {u.is_active ? "ACTIVE" : "DISABLED"}
                          </span>
                        </td>
                        <td>
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            disabled={isSelf}
                            onClick={() => void handleToggleActivation(u)}
                          >
                            {u.is_active ? (
                              <>
                                <UserX size={13} /> Deactivate
                              </>
                            ) : (
                              <>
                                <UserCheck size={13} /> Activate
                              </>
                            )}
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
