import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { apiFetch, BACKEND_URL } from "../services/api";
import { useAuth } from "../context/AuthContext";
import "./trails.css";

export function imageUrl(path) {
  return path?.startsWith("/") ? `${BACKEND_URL}${path}` : path;
}

export default function TrailsPage() {
  const { user } = useAuth();
  const [params, setParams] = useSearchParams();
  const q = params.get("q") || "";
  const [search, setSearch] = useState(q);
  const [trails, setTrails] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    apiFetch(`/trails?q=${encodeURIComponent(q)}`)
      .then(data => { if (active) setTrails(data.trails); })
      .catch(err => { if (active) setError(err.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [q]);
  return <div className="page-card">
    <div className="trail-heading">
      <h1>Planinarske staze</h1>
      {user?.role === "autor" && <Link className="trail-button" to="/trails/new">Dodaj stazu</Link>}
    </div>
    <form className="inline-form" onSubmit={e => { e.preventDefault(); setParams(search.trim() ? { q: search.trim() } : {}); }}>
      <input aria-label="Pretraga staza" placeholder="Naziv ili masiv" value={search} onChange={e => setSearch(e.target.value)} />
      <button>Pretraži</button>
    </form>
    {error && <p className="alert alert-error">{error}</p>}
    {loading ? <p>Učitavanje...</p> : trails.length === 0 ? <p>Nema staza za prikaz.</p> :
      <div className="trail-grid">{trails.map(t => <article className="trail-card" key={t.id}>
        {t.image && <img src={imageUrl(t.image)} alt={t.name} />}
        <h2><Link to={`/trails/${t.id}`}>{t.name}</Link></h2>
        <p>{t.massif} · {t.difficulty} · {t.length_km} km</p>
        <p>Vrh {t.summit_elevation_m} m · Ocena {t.average_rating ?? "—"}</p>
        <Link to={`/authors/${t.author_id}`}>{t.author_name}</Link>
      </article>)}</div>}
  </div>;
}
