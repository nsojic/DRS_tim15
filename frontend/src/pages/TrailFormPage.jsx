import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { apiFetch } from "../services/api";
import "./trails.css";

const fields = [
  ["name", "Naziv staze"], ["massif", "Planinski masiv"], ["trail_type", "Tip staze"],
  ["length_km", "Dužina (km)", "number"], ["elevation_gain_m", "Ukupan uspon (m)", "number"],
  ["summit_elevation_m", "Visina vrha (m)", "number"], ["latitude", "Geografska širina", "number"],
  ["longitude", "Geografska dužina", "number"], ["season", "Sezona"], ["time_of_day", "Doba dana"],
  ["duration_minutes", "Trajanje (min)", "number"], ["difficulty", "Težina", "select"],
  ["group_size", "Veličina grupe", "number"], ["equipment", "Potrebna oprema", "textarea"],
  ["route_description", "Opis po deonicama", "textarea"],
];

export default function TrailFormPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [form, setForm] = useState({ difficulty: "laka" });
  const [tags, setTags] = useState([]);
  const [image, setImage] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(Boolean(id));
  const [saving, setSaving] = useState(false);
  useEffect(() => {
    if (!id) return;
    let active = true;
    apiFetch(`/trails/${id}`).then(({ trail }) => {
      if (active) { setForm(trail); setTags(trail.tags || []); }
    }).catch(err => { if (active) setError(err.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [id]);
  async function submit(e) {
    e.preventDefault();
    setError(""); setSaving(true);
    const data = new FormData();
    fields.forEach(([key]) => data.append(key, form[key] ?? ""));
    data.append("tags", JSON.stringify(tags));
    if (image) data.append("image", image);
    try {
      const { trail } = await apiFetch(id ? `/trails/${id}` : "/trails", {
        method: id ? "PUT" : "POST", body: data,
      });
      navigate(`/trails/${trail.id}`);
    } catch (err) { setError(err.message); }
    finally { setSaving(false); }
  }
  return <div className="page-card">
    <h1>{id ? "Izmeni stazu" : "Nova staza"}</h1>
    {error && <p className="alert alert-error">{error}</p>}
    {loading ? <p>Učitavanje...</p> : <form onSubmit={submit}>
      {fields.map(([key, label, type]) => <label key={key}>{label}
        {type === "textarea" ? <textarea required value={form[key] || ""} onChange={e => setForm({ ...form, [key]: e.target.value })} /> :
          type === "select" ? <select value={form[key]} onChange={e => setForm({ ...form, [key]: e.target.value })}>
            {["laka", "srednja", "zahtevna"].map(v => <option key={v}>{v}</option>)}
          </select> : <input required type={type || "text"} step={type === "number" ? "any" : undefined}
            value={form[key] ?? ""} onChange={e => setForm({ ...form, [key]: e.target.value })} />}
      </label>)}
      <fieldset><legend>Dodatne oznake</legend>
        {["Markirana staza", "Izvor vode", "Planinarski dom", "Pogodno za decu", "Dozvoljeni ljubimci"].map(tag =>
          <label className="trail-check" key={tag}><input type="checkbox" checked={tags.includes(tag)}
            onChange={e => setTags(e.target.checked ? [...tags, tag] : tags.filter(t => t !== tag))} />{tag}</label>)}
      </fieldset>
      <label>Slika staze<input type="file" accept="image/png,image/jpeg,image/webp" onChange={e => setImage(e.target.files[0] || null)} /></label>
      <button disabled={saving}>Sačuvaj</button>
    </form>}
  </div>;
}
