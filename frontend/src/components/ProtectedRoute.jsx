import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

/**
 * Štiti React rutu:
 * - Ako se sesija još proverava -> prikazuje kratak tekst "Učitavanje..."
 * - Ako korisnik nije prijavljen -> prebacuje na /login
 * - Ako je prosleđen allowedRoles i korisnik nema tu ulogu -> prikazuje poruku o zabrani
 */
export default function ProtectedRoute({ children, allowedRoles }) {
  const { user, loading } = useAuth();

  if (loading) {
    return <div className="page-card">Učitavanje...</div>;
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return (
      <div className="page-card">
        <h2>Pristup odbijen</h2>
        <p>Nemate dozvolu za pregled ove stranice.</p>
      </div>
    );
  }

  return children;
}