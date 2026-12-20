// Dugme "Dodaj u omiljene / Ukloni iz omiljenih".
// Koristi se na stranici staze: <FavoriteButton trailId={trail.id} />
// Prikazuje se samo prijavljenim korisnicima.
import { useEffect, useState } from "react";
import { useAuth } from "../context/AuthContext";
import { apiFetch } from "../services/api";

export default function FavoriteButton({ trailId }) {
  const { user } = useAuth();
  const [isFavorite, setIsFavorite] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  // Pri otvaranju stranice proveravamo da li je staza već u omiljenima
  useEffect(() => {
    if (!user) return undefined;
    let active = true;
    apiFetch(`/trails/${trailId}/favorite`)
      .then((data) => {
        if (active) setIsFavorite(data.is_favorite);
      })
      .catch((err) => {
        if (active) setError(err.message);
      });
    return () => {
      active = false;
    };
  }, [trailId, user]);

  if (!user) return null;

  async function toggleFavorite() {
    setBusy(true);
    setError("");
    try {
      const data = await apiFetch(`/trails/${trailId}/favorite`, {
        method: isFavorite ? "DELETE" : "POST",
      });
      setIsFavorite(data.is_favorite);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="inline-form">
      <button type="button" onClick={toggleFavorite} disabled={busy}>
        {isFavorite ? "★ Ukloni iz omiljenih" : "☆ Dodaj u omiljene"}
      </button>
      {error && <span className="alert alert-error">{error}</span>}
    </div>
  );
}