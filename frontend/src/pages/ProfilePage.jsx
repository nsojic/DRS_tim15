import { useEffect, useState } from "react";
import { useAuth } from "../context/AuthContext";
import { BACKEND_URL, apiFetch } from "../services/api";

export default function ProfilePage() {
  const { user, setUser } = useAuth();

  const [form, setForm] = useState({
    first_name: user?.first_name || "",
    last_name: user?.last_name || "",
    email: user?.email || "",
    birth_date: user?.birth_date || "",
    gender: user?.gender || "",
    country: user?.country || "",
    street: user?.street || "",
    house_number: user?.house_number || "",
    password: "",
  });

  const [authorRequest, setAuthorRequest] = useState(null);
  const [avatarFile, setAvatarFile] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  // Kad korisnik ima ulogu "planinar", učitavamo status njegovog poslednjeg zahteva za autora
  useEffect(() => {
    if (user?.role !== "planinar") return;

    apiFetch("/users/me/author-request")
      .then((data) => setAuthorRequest(data.request))
      .catch(() => {});
  }, [user?.role]);

  function handleChange(e) {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  }

  async function handleSaveProfile(e) {
    e.preventDefault();
    setMessage("");
    setError("");
    setSaving(true);

    try {
      const payload = { ...form };
      // Šaljemo novu lozinku samo ako je korisnik nešto upisao u to polje
      if (!payload.password.trim()) {
        delete payload.password;
      }

      const data = await apiFetch("/users/me", {
        method: "PUT",
        body: JSON.stringify(payload),
      });
      setUser(data.user);
      setForm((prev) => ({ ...prev, password: "" }));
      setMessage("Profil je uspešno ažuriran.");
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function handleAvatarUpload(e) {
    e.preventDefault();
    setMessage("");
    setError("");

    if (!avatarFile) {
      setError("Prvo izaberite sliku.");
      return;
    }

    const formData = new FormData();
    formData.append("image", avatarFile);

    try {
      const data = await apiFetch("/users/me/avatar", {
        method: "POST",
        body: formData,
      });
      setUser(data.user);
      setAvatarFile(null);
      setMessage("Profilna slika je uspešno sačuvana.");
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleAuthorRequest() {
    setMessage("");
    setError("");

    try {
      const data = await apiFetch("/users/me/author-request", {
        method: "POST",
      });
      setAuthorRequest(data.request);
      setMessage("Zahtev za ulogu autora je uspešno poslat administratoru.");
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="page-card form-card">
      <h1>Moj profil</h1>
      <p className="muted">
        Uloga: <strong>{user?.role}</strong>
      </p>

      {error && <div className="alert alert-error">{error}</div>}
      {message && <div className="alert alert-success">{message}</div>}

      {/* Sekcija za profilnu sliku */}
      <div className="section">
        <h3>Profilna slika</h3>
        {user?.profile_image && (
          <img
            src={`${BACKEND_URL}${user.profile_image}`}
            alt="Profilna slika"
            className="avatar-preview"
          />
        )}
        <form onSubmit={handleAvatarUpload} className="inline-form">
          <input
            type="file"
            accept="image/png,image/jpeg,image/webp"
            onChange={(e) => setAvatarFile(e.target.files?.[0] || null)}
          />
          <button type="submit">Sačuvaj sliku</button>
        </form>
      </div>

      {/* Sekcija za izmenu podataka */}
      <form onSubmit={handleSaveProfile} className="section">
        <h3>Osnovni podaci</h3>
        <div className="form-grid">
          <label>
            Ime
            <input name="first_name" value={form.first_name} onChange={handleChange} required />
          </label>
          <label>
            Prezime
            <input name="last_name" value={form.last_name} onChange={handleChange} required />
          </label>
        </div>

        <label>
          Email
          <input name="email" type="email" value={form.email} onChange={handleChange} required />
        </label>

        <div className="form-grid">
          <label>
            Datum rođenja
            <input name="birth_date" type="date" value={form.birth_date} onChange={handleChange} required />
          </label>
          <label>
            Pol
            <select name="gender" value={form.gender} onChange={handleChange} required>
              <option value="Muški">Muški</option>
              <option value="Ženski">Ženski</option>
              <option value="Drugo">Drugo</option>
            </select>
          </label>
        </div>

        <label>
          Država
          <input name="country" value={form.country} onChange={handleChange} required />
        </label>

        <div className="form-grid">
          <label>
            Ulica
            <input name="street" value={form.street} onChange={handleChange} required />
          </label>
          <label>
            Broj
            <input name="house_number" value={form.house_number} onChange={handleChange} required />
          </label>
        </div>

        <label>
          Nova lozinka (ostavi prazno ako ne menjaš)
          <input
            name="password"
            type="password"
            value={form.password}
            onChange={handleChange}
            placeholder="Min. 6 karaktera"
          />
        </label>

        <button type="submit" disabled={saving}>
          {saving ? "Čuvanje..." : "Sačuvaj izmene"}
        </button>
      </form>

      {/* Sekcija za zahtev za ulogu autora (samo za planinare) */}
      {user?.role === "planinar" && (
        <div className="section">
          <h3>Status autora</h3>
          {authorRequest?.status === "pending" && (
            <div className="alert alert-warning">
              Vaš zahtev za ulogu autora čeka odluku administratora.
            </div>
          )}
          {authorRequest?.status === "rejected" && (
            <div className="alert alert-error">
              Poslednji zahtev je odbijen. Razlog:{" "}
              <strong>{authorRequest.rejection_reason}</strong>
            </div>
          )}
          {authorRequest?.status !== "pending" && (
            <button type="button" onClick={handleAuthorRequest}>
              Zatraži ulogu autora
            </button>
          )}
        </div>
      )}
    </div>
  );
}