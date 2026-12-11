import { useEffect, useState } from "react";
import { ArrowRight, MessageSquarePlus, Trash2, User as UserIcon } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { ErrorMessage } from "../components/ErrorMessage";
import { Loading } from "../components/Loading";
import { StatusBadge, UrgencyBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { extractApiErrorMessage } from "../services/api";
import { caseService } from "../services/caseService";
import { chatService } from "../services/chatService";
import type { ChatSession } from "../types/chat";
import type { SupportCaseStudent } from "../types/supportCase";

export function StudentDashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [cases, setCases] = useState<SupportCaseStudent[]>([]);
  const [loading, setLoading] = useState(true);
  const [creatingChat, setCreatingChat] = useState(false);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    const loadData = async () => {
      setLoading(true);
      setError(null);
      try {
        const [sessionList, caseList] = await Promise.all([
          chatService.listSessions(),
          caseService.listStudentCases(),
        ]);
        if (active) {
          setSessions(sessionList);
          setCases(caseList);
        }
      } catch (err) {
        if (active) {
          setError(extractApiErrorMessage(err));
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    void loadData();
    return () => {
      active = false;
    };
  }, []);

  const handleStartNewChat = async () => {
    setCreatingChat(true);
    setError(null);
    try {
      const created = await chatService.createSession();
      navigate(`/student/chat?sessionId=${created.id}`);
    } catch (err) {
      setError(extractApiErrorMessage(err));
      setCreatingChat(false);
    }
  };

  const handleDeleteChat = async (sessionId: string) => {
    if (
      !window.confirm(
        "Delete this chat session? Any already-submitted support cases will remain open."
      )
    ) {
      return;
    }
    setError(null);
    setDeletingId(sessionId);
    try {
      await chatService.deleteSession(sessionId);
      setSessions((prev) => prev.filter((s) => s.id !== sessionId));
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div>
      <div className="card">
        <div className="card-header">
          <div>
            <h1 style={{ marginBottom: "0.25rem", fontSize: "1.4rem" }}>
              Welcome, {user?.full_name}
            </h1>
            <p className="muted-text" style={{ margin: 0 }}>
              Describe your concern once, review tailored university recommendations, and track your centralized support case.
            </p>
          </div>
          <button
            type="button"
            className="btn"
            onClick={handleStartNewChat}
            disabled={creatingChat}
          >
            <MessageSquarePlus size={17} />
            {creatingChat ? "Starting Chat..." : "Start New Chat"}
          </button>
        </div>

        <div style={{ display: "flex", gap: "1.5rem", flexWrap: "wrap", alignItems: "center" }}>
          <div style={{ display: "inline-flex", alignItems: "center", gap: "0.45rem" }}>
            <UserIcon size={16} color="#52657d" />
            <span>
              <strong>University ID:</strong> <span className="mono">{user?.university_id}</span>
            </span>
          </div>
          <div>
            <strong>Email:</strong> {user?.email}
          </div>
          <div>
            <strong>Auth Provider:</strong> <span className="badge badge-gray">{user?.auth_provider}</span>
          </div>
        </div>
      </div>

      <ErrorMessage message={error} />
      {loading && <Loading label="Loading chat sessions and support cases..." />}

      {!loading && (
        <div className="grid-2">
          <section className="card">
            <div className="card-header">
              <h2 style={{ margin: 0, fontSize: "1.1rem" }}>Previous Chat Sessions ({sessions.length})</h2>
              <Link to="/student/chat" className="btn btn-secondary btn-sm">
                Open Chat
              </Link>
            </div>
            {sessions.length === 0 ? (
              <p className="muted-text">No chat sessions yet. Click "Start New Chat" to begin.</p>
            ) : (
              <div className="table-wrap">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Title / Summary</th>
                      <th>Updated</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {sessions.map((s) => (
                      <tr key={s.id}>
                        <td>
                          <div><strong>{s.title || "Untitled Session"}</strong></div>
                          {s.latest_concern_summary && (
                            <div className="muted-text" style={{ fontSize: "0.8rem" }}>
                              {s.latest_concern_summary}
                            </div>
                          )}
                        </td>
                        <td className="muted-text" style={{ whiteSpace: "nowrap" }}>
                          {new Date(s.updated_at).toLocaleString()}
                        </td>
                        <td>
                          <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
                            <Link
                              to={`/student/chat?sessionId=${s.id}`}
                              className="btn btn-secondary btn-sm"
                            >
                              Resume
                              <ArrowRight size={14} />
                            </Link>
                            <button
                              type="button"
                              className="btn btn-secondary btn-sm"
                              style={{ color: "var(--danger-text)" }}
                              disabled={deletingId === s.id}
                              onClick={() => void handleDeleteChat(s.id)}
                            >
                              <Trash2 size={14} />
                              {deletingId === s.id ? "..." : "Delete"}
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          <section className="card">
            <div className="card-header">
              <h2 style={{ margin: 0, fontSize: "1.1rem" }}>My Support Cases ({cases.length})</h2>
              <Link to="/student/cases" className="btn btn-secondary btn-sm">
                View All Cases
              </Link>
            </div>
            {cases.length === 0 ? (
              <p className="muted-text">
                No support cases submitted yet. Cases are created only after you confirm a recommendation in chat.
              </p>
            ) : (
              <div className="table-wrap">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Reference</th>
                      <th>Department</th>
                      <th>Urgency</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {cases.map((c) => (
                      <tr key={c.id}>
                        <td className="mono">
                          <Link to={`/cases/${c.case_reference}`}>
                            <strong>{c.case_reference}</strong>
                          </Link>
                        </td>
                        <td>{c.primary_department_name}</td>
                        <td>
                          <UrgencyBadge urgency={c.urgency} />
                        </td>
                        <td>
                          <StatusBadge status={c.status} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
