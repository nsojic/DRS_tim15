// Adresa Flask API-ja (čita iz .env ako postoji, inače koristi lokalni backend)
export const API_URL = import.meta.env.VITE_API_URL || "http://localhost:5000/api";

// Osnovna adresa backenda (koristi se za prikaz slika sa /uploads/...)
export const BACKEND_URL = API_URL.replace(/\/api\/?$/, "");

const TOKEN_KEY = "hiking_access_token";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function removeToken() {
  localStorage.removeItem(TOKEN_KEY);
}

/**
 * Zajednička funkcija za sve HTTP pozive ka Flask backendu.
 * - Automatski dodaje Authorization: Bearer <token> ako je korisnik prijavljen.
 * - Podržava i običan JSON i FormData (za upload profilne slike).
 */
export async function apiFetch(endpoint, options = {}) {
  const token = getToken();
  const isFormData = options.body instanceof FormData;

  const headers = {
    ...(options.headers || {}),
  };

  // Za FormData NE postavljamo Content-Type ručno, jer browser sam dodaje boundary
  if (!isFormData && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_URL}${endpoint}`, {
    ...options,
    headers,
  });

  // Bezbedno čitanje JSON odgovora (čak i ako server vrati prazan odgovor)
  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const error = new Error(data.error || "Došlo je do greške na serveru.");
    error.status = response.status;
    error.data = data;
    throw error;
  }

  return data;
}