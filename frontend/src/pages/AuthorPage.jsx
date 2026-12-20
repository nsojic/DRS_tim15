import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { apiFetch } from "../services/api";
import { imageUrl } from "./TrailsPage";

export default function AuthorPage() {
  const { id } = useParams();
  const [author, setAuthor] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    setAuthor(null); setError("");
    apiFetch(`/authors/${id}`).then(data => { if (active) setAuthor(data.author); })
      .catch(err => { if (active) setError(err.message); });
    return () => { active = false; };
  }, [id]);
  if (!author) return <div className="page-card">{error || "Učitavanje..."}</div>;
  return <div className="page-card">
    <h1>{author.name}</h1>
    {author.profile_image && <img className="avatar-preview" src={imageUrl(author.profile_image)} alt="Autor" />}
    <p>Na platformi od {author.joined_at?.slice(0, 10)}</p>
    <p>Broj staza: {author.trail_count} · Prosečna ocena: {author.average_rating ?? "—"}</p>
    <p>Najviši osvojeni vrh: {author.highest_summit_m == null ? "—" : `${author.highest_summit_m} m`}</p>
    <h2>Objavljene staze</h2>
    <ul>{author.trails.map(t => <li key={t.id}><Link to={`/trails/${t.id}`}>{t.name}</Link></li>)}</ul>
  </div>;
}
