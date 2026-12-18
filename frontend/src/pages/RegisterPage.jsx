import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const EMAIL_REGEX = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

const INITIAL_FORM = {
  first_name: "",
  last_name: "",
  email: "",
  password: "",
  birth_date: "",
  gender: "",
  country: "",
  street: "",
  house_number: "",
};

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState(INITIAL_FORM);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [submitting, setSubmitting] = useState(false);

  function handleChange(e) {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  }

  function validate() {
    for (const [key, value] of Object.entries(form)) {
      if (!value.trim()) {
        return `Sva polja su obavezna (nedostaje: ${key}).`;
      }
    }
    if (!EMAIL_REGEX.test(form.email.trim())) {
      return "Email adresa nije validna.";
    }
    if (form.password.length < 6) {
      return "Lozinka mora imati najmanje 6 karaktera.";
    }
    const today = new Date().toISOString().split("T")[0];
    if (form.birth_date >= today) {
      return "Datum rođenja mora biti u prošlosti.";
    }
    return "";
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setSuccess("");

    const validationError = validate();
    if (validationError) {
      setError(validationError);
      return;
    }

    setSubmitting(true);
    try {
      await register({
        ...form,
        email: form.email.trim().toLowerCase(),
      });
      setSuccess("Nalog je uspešno kreiran! Preusmeravanje na prijavu...");
      setTimeout(() => navigate("/login"), 1200);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="page-card form-card">
      <h1>Registracija</h1>

      {error && <div className="alert alert-error">{error}</div>}
      {success && <div className="alert alert-success">{success}</div>}

      <form onSubmit={handleSubmit} noValidate>
        <div className="form-grid">
          <label>
            Ime
            <input name="first_name" value={form.first_name} onChange={handleChange} />
          </label>

          <label>
            Prezime
            <input name="last_name" value={form.last_name} onChange={handleChange} />
          </label>
        </div>

        <label>
          Email
          <input name="email" type="email" value={form.email} onChange={handleChange} />
        </label>

        <label>
          Lozinka (min. 6 karaktera)
          <input name="password" type="password" value={form.password} onChange={handleChange} />
        </label>

        <div className="form-grid">
          <label>
            Datum rođenja
            <input name="birth_date" type="date" value={form.birth_date} onChange={handleChange} />
          </label>

          <label>
            Pol
            <select name="gender" value={form.gender} onChange={handleChange}>
              <option value="">Izaberi...</option>
              <option value="Muški">Muški</option>
              <option value="Ženski">Ženski</option>
              <option value="Drugo">Drugo</option>
            </select>
          </label>
        </div>

        <label>
          Država
          <input name="country" value={form.country} onChange={handleChange} />
        </label>

        <div className="form-grid">
          <label>
            Ulica
            <input name="street" value={form.street} onChange={handleChange} />
          </label>

          <label>
            Broj
            <input name="house_number" value={form.house_number} onChange={handleChange} />
          </label>
        </div>

        <button type="submit" disabled={submitting}>
          {submitting ? "Registracija..." : "Kreiraj nalog"}
        </button>
      </form>

      <p className="muted">
        Već imaš nalog? <Link to="/login">Prijavi se</Link>
      </p>
    </div>
  );
}