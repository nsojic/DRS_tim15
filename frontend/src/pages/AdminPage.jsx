import { useEffect, useState } from "react";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../services/api";
import { createSocket } from "../services/socket";

export default function AdminPage() {
  const { user: currentAdmin } = useAuth();

  const [users, setUsers] = useState([]);
  const [requests, setRequests] = useState([]);
  // Čuva tekst razloga odbijanja po ID-ju zahteva: { [requestId]: "tekst" }
  const [reasons, setReasons] = useState({});
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(true);

  async function loadAdminData() {
    setError("");
    try {
      const [usersData, requestsData] = await Promise.all([
        apiFetch("/admin/users"),
        apiFetch("/admin/author-requests"),
      ]);
      setUsers(usersData.users || []);
      setRequests(requestsData.requests || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

    useEffect(() => {
    loadAdminData();

    // WebSocket osluškivač — novi zahtevi za ulogu autora se pojavljuju uživo, bez osvežavanja
    const socket = createSocket();

    socket.on("admin_new_author_request", (newRequest) => {
      // Dodajemo zahtev na vrh liste (ako ga već nemamo)
      setRequests((prev) =>
        prev.some((r) => r.id === newRequest.id) ? prev : [newRequest, ...prev]
      );
      setMessage(`Novi zahtev za ulogu autora: ${newRequest.user_name} (${newRequest.user_email})`);
    });

    // Kad admin napusti stranicu, zatvaramo konekciju
    return () => {
      socket.disconnect();
    };
  }, []);

  async function handleDeleteUser(userId, email) {
    if (!window.confirm(`Da li ste sigurni da želite da obrišete nalog ${email}?`)) {
      return;
    }

    setError("");
    setMessage("");
    try {
      await apiFetch(`/admin/users/${userId}`, { method: "DELETE" });
      setMessage(`Korisnik ${email} je obrisan.`);
      await loadAdminData();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleApprove(requestId) {
    setError("");
    setMessage("");
    try {
      await apiFetch(`/admin/author-requests/${requestId}/approve`, {
        method: "POST",
      });
      setMessage("Zahtev je odobren — korisnik sada ima ulogu autora.");
      await loadAdminData();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleReject(requestId) {
    const reason = (reasons[requestId] || "").trim();
    if (!reason) {
      setError("Morate uneti razlog odbijanja pre odbijanja zahteva.");
      return;
    }

    setError("");
    setMessage("");
    try {
      await apiFetch(`/admin/author-requests/${requestId}/reject`, {
        method: "POST",
        body: JSON.stringify({ reason }),
      });
      setReasons((prev) => ({ ...prev, [requestId]: "" }));
      setMessage("Zahtev je odbijen.");
      await loadAdminData();
    } catch (err) {
      setError(err.message);
    }
  }

  if (loading) {
    return <div className="page-card">Učitavanje admin panela...</div>;
  }

  return (
    <div className="page-card">
      <h1>Admin panel</h1>

      {error && <div className="alert alert-error">{error}</div>}
      {message && <div className="alert alert-success">{message}</div>}

      {/* Sekcija 1: Zahtevi za ulogu autora */}
      <section className="section">
        <h2>Zahtevi za ulogu autora ({requests.length})</h2>
        {requests.length === 0 ? (
          <p className="muted">Trenutno nema zahteva.</p>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Korisnik</th>
                <th>Email</th>
                <th>Status</th>
                <th>Akcija / Razlog</th>
              </tr>
            </thead>
            <tbody>
              {requests.map((req) => (
                <tr key={req.id}>
                  <td>{req.user_name}</td>
                  <td>{req.user_email}</td>
                  <td>{req.status}</td>
                  <td>
                    {req.status === "pending" ? (
                      <div className="admin-actions">
                        <button type="button" onClick={() => handleApprove(req.id)}>
                          Odobri
                        </button>
                        <input
                          type="text"
                          placeholder="Razlog odbijanja..."
                          value={reasons[req.id] || ""}
                          onChange={(e) =>
                            setReasons((prev) => ({
                              ...prev,
                              [req.id]: e.target.value,
                            }))
                          }
                        />
                        <button
                          type="button"
                          className="btn-danger"
                          onClick={() => handleReject(req.id)}
                        >
                          Odbij
                        </button>
                      </div>
                    ) : req.status === "rejected" ? (
                      <span className="muted">Razlog: {req.rejection_reason}</span>
                    ) : (
                      <span className="muted">Odobreno</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      {/* Sekcija 2: Svi korisnici */}
      <section className="section">
        <h2>Korisnici platforme ({users.length})</h2>
        <table className="data-table">
          <thead>
            <tr>
              <th>Ime i prezime</th>
              <th>Email</th>
              <th>Uloga</th>
              <th>Akcija</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id}>
                <td>
                  {u.first_name} {u.last_name}
                </td>
                <td>{u.email}</td>
                <td>{u.role}</td>
                <td>
                  {u.id === currentAdmin?.id ? (
                    <span className="muted">Vaš nalog</span>
                  ) : (
                    <button
                      type="button"
                      className="btn-danger"
                      onClick={() => handleDeleteUser(u.id, u.email)}
                    >
                      Obriši
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}