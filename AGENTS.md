# Pravila projekta — Platforma za razmenu planinarskih staza i uspona

## Arhitektura i tehnologije
- Backend (`backend/`): Python 3.9+, Flask, SQLAlchemy ORM (PostgreSQL ili MySQL, zabranjen SQLite), Flask-JWT-Extended, Redis.
- Frontend (`frontend/`): React + Vite (bez nepotrebnih UI frameworka bez dogovora).
- Worker (`worker/`): zasebni Python procesi za email, PDF izveštaje i proveru nevremena.
- Infrastruktura: Docker Compose za sve komponente (Client, Engine, Database, Redis).

## Podela po granama
- `feature/auth` (Clan 1): autentifikacija, profili, admin panel, Redis blokada prijave i JWT crna lista.
- `feature/trails` (Clan 2): staze CRUD, ocene, komentari, profil autora, Redis keš staza i autora.
- `feature/logs-ws` (Clan 3): dnevnik prelazaka, omiljene i praćene staze, WebSocket, email proces.
- `feature/weather-devops` (Clan 4): Open-Meteo prognoza, Redis Circuit Breaker, storm worker, PDF izveštaj, Docker.

## Obavezna pravila rada
- Radi isključivo u malim koracima: jedan fajl / jedna funkcionalnost po commit-u.
- Ne dodaj nove biblioteke bez odobrenja tima.
- Ne menjaj tuđe Blueprint-ove i modele bez dogovora.
- Sve tajne, URL-ove i vremenske pragove (TTL, lockout, CB timeout) čitaj iz `.env`.
- Validacija mora postojati i na klijentu i na serveru; lozinke se čuvaju isključivo hešovane.
- Svaku novu funkcionalnost prate automatski testovi (uključujući prazan unos i greške servera).
- Posle svake izmene ukratko navedi koje si fajlove promenio i zašto.