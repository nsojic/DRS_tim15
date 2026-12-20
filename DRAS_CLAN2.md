# Staze i autori

API je dostupan pod /api.

- GET /trails?q=... i GET /trails/popular
- POST /trails, PUT i DELETE /trails/<id>
- GET /trails/<id>, POST /trails/<id>/rating sa JSON poljem value
- POST /trails/<id>/comments sa poljima title, text i opcionim image
- GET /authors/<id> i GET /authors/top

Kreiranje i izmena staze prihvataju JSON ili multipart formu. Polje tags je lista tekstova, odnosno JSON niz u multipart formi. Slike se čuvaju u postojećem uploads folderu.

## Povezivanje sa ostalim članovima

Sa članom 3 usaglasiti tabelu trail_logs sa kolonama user_id i trail_id. Profil autora računa najviši vrh iz te tabele kada postoji. Ako dnevnik koristi druga imena, prilagoditi upit u author_profile funkciji.

Za email član 3 treba da registruje funkciju app.extensions["enqueue_email"] koja prihvata to, subject i body i odmah zakazuje slanje u zasebnom procesu. Poziv se izvršava nakon upisa komentara. Dok proces nije povezan, aplikacija beleži upozorenje i email se ne šalje.

Sa članom 4 usaglasiti Redis ključeve weather:forecast:<lat sa 2 decimale>:<lon sa 2 decimale> i weather:backup:<lat>:<lon>. Pri promeni koordinata brišu se stari ključevi. Ako se dogovore druga imena, prilagoditi invalidate_forecast.

Liste staza i autora imaju podrazumevani TTL 300 sekundi. Vrednost se podešava kroz TRAIL_CACHE_TTL_SECONDS u .env.

## Provera

Iz backend foldera pokrenuti python -m pytest tests/test_trails.py. Testovi pokrivaju validaciju i rad keša sa simuliranim Redis klijentom. Za proveru kompletnog toka potrebni su MySQL, Redis i povezani procesi tima.
