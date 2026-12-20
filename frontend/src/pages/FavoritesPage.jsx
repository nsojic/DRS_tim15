// Lista omiljenih staza prijavljenog korisnika.
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiFetch } from "../services/api";
import { imageUrl } from "./TrailsPage";
import "./trails.css";

export default function FavoritesPage() {
  const [trails, setTrails] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    apiFetch("/favorites")
      .then((data) => {
        if (active) setTrails(data.trails || []);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function removeFavorite(trailId) {
    setError("");
    try {
      await apiFetch(`/trails/${trailId}/favorite`, { method: "DELETE" });
      // Uklanjamo stazu iz prikaza bez ponovnog učitavanja cele liste
      setTrails((prev) => prev.filter((t) => t.id !== trailId));
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="page-card">
      <h1>Omiljene staze</h1>
      {error && <p className="alert alert-error">{error}</p>}
      {loading ? (
        <p>Učitavanje...</p>
      ) : trails.length === 0 ? (
        <p className="muted">
          Još nemate omiljenih staza. Otvorite neku <Link to="/trails">stazu</Link> i kliknite „Dodaj u omiljene".
        </p>
      ) : (
        <div className="trail-grid">
          {trails.map((t) => (
            <article className="trail-card" key={t.id}>
              {t.image && <img src={imageUrl(t.image)} alt={t.name} />}
              <h2>
                <Link to={`/trails/${t.id}`}>{t.name}</Link>
              </h2>
              <p>
                {t.massif} · {t.difficulty} · {t.length_km} km
              </p>
              <button type="button" className="btn-danger" onClick={() => removeFavorite(t.id)}>
                Ukloni iz omiljenih
              </button>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}