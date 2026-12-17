import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const EMAIL_REGEX = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [remainingAttempts, setRemainingAttempts] = useState(null);
  const [lockoutSeconds, setLockoutSeconds] = useState(0);
  const [submitting, setSubmitting] = useState(false);

  // Odbrojava sekunde blokade uživo (npr. 45, 44, 43... dok Redis ne otključa nalog)
  useEffect(() => {
    if (lockoutSeconds <= 0) return;

    const timer = setInterval(() => {
      setLockoutSeconds((prev) => (prev > 1 ? prev - 1 : 0));
    }, 1000);

    return () => clearInterval(timer);
  }, [lockoutSeconds]);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setRemainingAttempts(null);

    const trimmedEmail = email.trim().toLowerCase();

    // Klijentska validacija pre slanja zahteva serveru
    if (!trimmedEmail || !password) {
      setError("Unesite email i lozinku.");
      return;
    }
    if (!EMAIL_REGEX.test(trimmedEmail)) {
      setError("Email adresa nije validna.");
      return;
    }

    setSubmitting(true);
    try {
      const loggedInUser = await login(trimmedEmail, password);
      if (loggedInUser.role === "admin") {
        navigate("/admin");
      } else {
        navigate("/profile");
      }
    } catch (err) {
      setError(err.message);
      if (err.data?.retry_after) {
        setLockoutSeconds(err.data.retry_after);
      } else if (typeof err.data?.remaining_attempts === "number") {
        setRemainingAttempts(err.data.remaining_attempts);
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="page-card form-card">
      <h1>Prijava</h1>

      {error && <div className="alert alert-error">{error}</div>}

      {remainingAttempts !== null && lockoutSeconds === 0 && (
        <div className="alert alert-warning">
          Preostalo pokušaja pre blokade: <strong>{remainingAttempts}</strong>
        </div>
      )}

      {lockoutSeconds > 0 && (
        <div className="alert alert-warning">
          Nalog je blokiran. Pokušajte ponovo za <strong>{lockoutSeconds}s</strong>.
        </div>
      )}

      <form onSubmit={handleSubmit} noValidate>
        <label>
          Email
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="pera@example.com"
          />
        </label>

        <label>
          Lozinka
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Unesite lozinku"
          />
        </label>

        <button type="submit" disabled={submitting || lockoutSeconds > 0}>
          {submitting
            ? "Prijavljivanje..."
            : lockoutSeconds > 0
              ? `Sačekajte ${lockoutSeconds}s`
              : "Prijavi se"}
        </button>
      </form>

      <p className="muted">
        Nemaš nalog? <Link to="/register">Registruj se</Link>
      </p>
    </div>
  );
}