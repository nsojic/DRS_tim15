import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { apiFetch } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { imageUrl } from "./TrailsPage";
import "./trails.css";

export default function TrailDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [trail, setTrail] = useState(null);
  const [error, setError] = useState("");
  const load = useCallback(() => apiFetch(`/trails/${id}`).then(data => setTrail(data.trail)), [id]);
  useEffect(() => { setTrail(null); setError(""); load().catch(err => setError(err.message)); }, [load]);
  async function rate(value) {
    try {
      setError("");
      const data = await apiFetch(`/trails/${id}/rating`, { method: "POST", body: JSON.stringify({ value }) });
      setTrail(data.trail);
    } catch (err) { setError(err.message); }
  }
  async function remove() {
    if (!window.confirm("Obrisati stazu?")) return;
    try { await apiFetch(`/trails/${id}`, { method: "DELETE" }); navigate("/trails"); }
    catch (err) { setError(err.message); }
  }
  if (!trail) return <div className="page-card">{error || "Učitavanje..."}</div>;
  return <div className="page-card">
    <h1>{trail.name}</h1>
    {trail.image && <img className="trail-cover" src={imageUrl(trail.image)} alt={trail.name} />}
    <p>Autor: {trail.author_name}</p>
    {user?.id === trail.author_id && <div className="inline-form">
      <Link className="trail-button" to={`/trails/${id}/edit`}>Izmeni</Link>
      <button className="btn-danger" onClick={remove}>Obriši</button>
    </div>}
    <dl className="trail-facts">
      {Object.entries({
        Masiv: trail.massif, Tip: trail.trail_type, "Dužina (km)": trail.length_km,
        "Uspon (m)": trail.elevation_gain_m, "Vrh (m)": trail.summit_elevation_m,
        Koordinate: `${trail.latitude}, ${trail.longitude}`, Sezona: trail.season,
        "Doba dana": trail.time_of_day, "Trajanje (min)": trail.duration_minutes,
        Težina: trail.difficulty, Grupa: trail.group_size, Oprema: trail.equipment,
        Oznake: trail.tags?.join(", ") || "—",
      }).map(([k,v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}
    </dl>
    <h2>Opis rute</h2><p className="trail-text">{trail.route_description}</p>
    <h2>Ocena {trail.average_rating ?? "—"} ({trail.rating_count})</h2>
    {user && <div className="inline-form">{[1,2,3,4,5].map(n => <button key={n} onClick={() => rate(n)}>{n}</button>)}</div>}
    {error && <p className="alert alert-error">{error}</p>}
  </div>;
}
