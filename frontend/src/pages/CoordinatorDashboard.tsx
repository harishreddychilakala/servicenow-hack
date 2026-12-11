import { useCallback, useEffect, useState } from "react";
import { ArrowRight, RefreshCw, Users } from "lucide-react";
import { Link } from "react-router-dom";
import { ErrorMessage } from "../components/ErrorMessage";
import { Loading } from "../components/Loading";
import { StatusBadge, UrgencyBadge } from "../components/StatusBadge";
import { extractApiErrorMessage } from "../services/api";
import { caseService } from "../services/caseService";
import { departmentService } from "../services/departmentService";
import type { Department } from "../types/department";
import type { CaseStatus, SupportCaseStaff } from "../types/supportCase";
import type { UrgencyLevel } from "../types/triage";

const STATUS_OPTIONS: CaseStatus[] = [
  "NEW",
  "TRIAGED",
  "AWAITING_REVIEW",
  "ASSIGNED",
  "IN_PROGRESS",
  "WAITING_FOR_STUDENT",
  "RESOLVED",
  "CLOSED",
];

export function CoordinatorDashboard() {
  const [cases, setCases] = useState<SupportCaseStaff[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);

  const [deptFilter, setDeptFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState<CaseStatus | "">("");
  const [urgencyFilter, setUrgencyFilter] = useState<UrgencyLevel | "">("");
  const [overdueOnly, setOverdueOnly] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadDepartments = async () => {
      try {
        const data = await departmentService.listActiveDepartments();
        setDepartments(data);
      } catch {
        // Non-blocking
      }
    };
    void loadDepartments();
  }, []);

  const loadCases = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await caseService.listDepartmentCases({
        department_code: deptFilter || undefined,
        status: statusFilter,
        urgency: urgencyFilter,
        overdue_only: overdueOnly,
      });
      setCases(data);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [deptFilter, statusFilter, urgencyFilter, overdueOnly]);

  useEffect(() => {
    void loadCases();
  }, [loadCases]);

  const awaitingReviewCount = cases.filter((c) => c.status === "AWAITING_REVIEW").length;
  const highUrgencyCount = cases.filter((c) => c.urgency === "HIGH").length;
  const overdueCount = cases.filter((c) => c.is_overdue).length;
  const unassignedCount = cases.filter((c) => !c.assigned_staff_id).length;

  return (
    <div>
      <div className="card">
        <div className="card-header" style={{ marginBottom: "0.4rem" }}>
          <div>
            <h1 style={{ marginBottom: "0.2rem", fontSize: "1.4rem" }}>
              <Users size={22} style={{ verticalAlign: "middle", marginRight: "0.4rem" }} />
              Cross-Department Case Oversight
            </h1>
            <p className="muted-text" style={{ margin: 0 }}>
              Monitor incoming cases across departments, assign staff, and share centralized cases with additional departments without creating duplicates.
            </p>
          </div>
          <button type="button" className="btn btn-secondary btn-sm" onClick={() => void loadCases()}>
            <RefreshCw size={14} /> Refresh
          </button>
        </div>
      </div>

      <div className="grid-stats">
        <div className="stat-card">
          <div className="stat-label">Cases in Scope</div>
          <div className="stat-value">{cases.length}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Awaiting Review</div>
          <div className="stat-value">{awaitingReviewCount}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">High Urgency</div>
          <div className="stat-value">{highUrgencyCount}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Unassigned</div>
          <div className="stat-value">{unassignedCount}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Overdue SLA</div>
          <div className="stat-value">{overdueCount}</div>
        </div>
      </div>

      <section className="card">
        <div className="filters-row">
          <div className="form-group">
            <label htmlFor="coordDept" className="form-label">
              Participating Department
            </label>
            <select
              id="coordDept"
              className="form-select"
              value={deptFilter}
              onChange={(e) => setDeptFilter(e.target.value)}
            >
              <option value="">All Departments</option>
              {departments.map((d) => (
                <option key={d.id} value={d.code}>
                  {d.name} ({d.code})
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="coordStatus" className="form-label">
              Status
            </label>
            <select
              id="coordStatus"
              className="form-select"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value as CaseStatus | "")}
            >
              <option value="">All Statuses</option>
              {STATUS_OPTIONS.map((st) => (
                <option key={st} value={st}>
                  {st}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="coordUrgency" className="form-label">
              Urgency
            </label>
            <select
              id="coordUrgency"
              className="form-select"
              value={urgencyFilter}
              onChange={(e) => setUrgencyFilter(e.target.value as UrgencyLevel | "")}
            >
              <option value="">All Urgencies</option>
              <option value="HIGH">HIGH</option>
              <option value="MEDIUM">MEDIUM</option>
              <option value="LOW">LOW</option>
            </select>
          </div>

          <label style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem", paddingBottom: "0.5rem" }}>
            <input
              type="checkbox"
              checked={overdueOnly}
              onChange={(e) => setOverdueOnly(e.target.checked)}
            />
            Overdue only
          </label>
        </div>

        <ErrorMessage message={error} />
        {loading && <Loading label="Loading coordinator case queue..." />}

        {!loading && cases.length === 0 && !error && (
          <p className="muted-text">No cases found matching the selected filters.</p>
        )}

        {!loading && cases.length > 0 && (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Reference</th>
                  <th>Student</th>
                  <th>Primary Dept</th>
                  <th>Category</th>
                  <th>Urgency</th>
                  <th>Status</th>
                  <th>Assigned To</th>
                  <th>Human Review</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {cases.map((c) => (
                  <tr key={c.id}>
                    <td className="mono">
                      <strong>{c.case_reference}</strong>
                      {c.is_overdue && (
                        <div>
                          <span className="badge badge-red">OVERDUE</span>
                        </div>
                      )}
                    </td>
                    <td>
                      <div>{c.student_name}</div>
                      <div className="mono muted-text" style={{ fontSize: "0.78rem" }}>
                        {c.student_university_id}
                      </div>
                    </td>
                    <td>{c.primary_department_name}</td>
                    <td>
                      <span className="badge badge-gray">{c.concern_category}</span>
                    </td>
                    <td>
                      <UrgencyBadge urgency={c.urgency} />
                    </td>
                    <td>
                      <StatusBadge status={c.status} />
                    </td>
                    <td>{c.assigned_professional_name || "Unassigned"}</td>
                    <td>
                      {c.requires_human_review ? (
                        <span className="badge badge-red">Required</span>
                      ) : (
                        <span className="badge badge-gray">Standard</span>
                      )}
                    </td>
                    <td>
                      <Link
                        to={`/cases/${c.case_reference}`}
                        className="btn btn-sm"
                      >
                        Coordinate <ArrowRight size={14} />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
