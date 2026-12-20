import { BrowserRouter, Link, Navigate, Route, Routes } from "react-router-dom";
import ProtectedRoute from "./components/ProtectedRoute";
import { AuthProvider, useAuth } from "./context/AuthContext";
import AdminPage from "./pages/AdminPage";
import LoginPage from "./pages/LoginPage";
import ProfilePage from "./pages/ProfilePage";
import RegisterPage from "./pages/RegisterPage";
import TrailsPage from "./pages/TrailsPage";
import TrailFormPage from "./pages/TrailFormPage";
import TrailDetailPage from "./pages/TrailDetailPage";
import AuthorPage from "./pages/AuthorPage";
import FavoritesPage from "./pages/FavoritesPage";

function Navbar() {
  const { user, logout } = useAuth();

  return (
    <nav className="navbar">
      <Link to="/" className="brand">
        Planinarske staze
      </Link>

      <div className="nav-links">
        <Link to="/trails">Staze</Link>
        {!user ? (
          <>
            <Link to="/login">Prijava</Link>
            <Link to="/register">Registracija</Link>
          </>
        ) : (
          <>
            <Link to="/profile">Moj profil ({user.role})</Link>
                        <Link to="/favorites">Omiljene</Link>
            {user.role === "admin" && <Link to="/admin">Admin panel</Link>}
            <button type="button" className="btn-link" onClick={logout}>
              Odjava
            </button>
          </>
        )}
      </div>
    </nav>
  );
}

function HomeRedirect() {
  const { user, loading } = useAuth();
  if (loading) return <div className="page-card">Učitavanje...</div>;
  if (!user) return <Navigate to="/login" replace />;
  return <Navigate to={user.role === "admin" ? "/admin" : "/profile"} replace />;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Navbar />
        <main className="container">
          <Routes>
            <Route path="/trails" element={<TrailsPage />} />
            <Route path="/trails/new" element={<ProtectedRoute allowedRoles={["autor"]}><TrailFormPage /></ProtectedRoute>} />
            <Route path="/trails/:id/edit" element={<ProtectedRoute allowedRoles={["autor"]}><TrailFormPage /></ProtectedRoute>} />
            <Route path="/trails/:id" element={<TrailDetailPage />} />
            <Route path="/authors/:id" element={<AuthorPage />} />
                        <Route path="/favorites" element={<ProtectedRoute><FavoritesPage /></ProtectedRoute>} />
            <Route path="/" element={<HomeRedirect />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />

            <Route
              path="/profile"
              element={
                <ProtectedRoute>
                  <ProfilePage />
                </ProtectedRoute>
              }
            />

            <Route
              path="/admin"
              element={
                <ProtectedRoute allowedRoles={["admin"]}>
                  <AdminPage />
                </ProtectedRoute>
              }
            />

            {/* TODO (Clan 2, 3, 4): ovde dodati rute za staze, dnevnik i prognozu */}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </BrowserRouter>
    </AuthProvider>
  );
}
