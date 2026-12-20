#Sledeći fajl je backend\app\__init__.py — glavni fajl koji spaja sve što si do sada napravio: bazu (db), JWT, crnu listu u Redis-u, CORS (dozvoljava samo React klijent), 
# uploadovane slike i sva tri Blueprint-a (auth, users, admin).
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from app.config import Config
from app.extensions import db, init_redis, jwt, socketio
from app.services.redis_auth import is_token_blacklisted


def create_app(config_override=None):
    app = Flask(__name__)
    app.config.from_object(Config)

    # Omogućava testovima da ubace sopstvenu konfiguraciju bez menjanja .env fajla
    if config_override:
        app.config.update(config_override)

    # CORS: dozvoljava zahteve samo sa URL-a React klijenta (prema specifikaciji)
    CORS(app, resources={r"/api/*": {"origins": app.config["CLIENT_ORIGIN"]}})

    # Povezivanje ekstenzija sa Flask aplikacijom
    db.init_app(app)
    jwt.init_app(app)

    # WebSocket: dozvoljava konekciju samo sa URL-a React klijenta
    socketio.init_app(app, cors_allowed_origins=app.config["CLIENT_ORIGIN"])

    # Ako testovi nisu već ubacili lažni Redis, povezujemo se na pravi Redis iz .env
    if not app.config.get("SKIP_REDIS_INIT"):
        init_redis(app)

    # Provera crne liste: pokreće se AUTOMATSKI na svakoj @jwt_required ruti
    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(jwt_header, jwt_payload):
        jti = jwt_payload["jti"]
        return is_token_blacklisted(jti)

    @jwt.revoked_token_loader
    def revoked_token_response(jwt_header, jwt_payload):
        return jsonify({"error": "Token je odjavljen. Prijavite se ponovo."}), 401

    @jwt.unauthorized_loader
    def missing_token_response(err_msg):
        return jsonify({"error": "Nedostaje pristupni token."}), 401

    @jwt.invalid_token_loader
    def invalid_token_response(err_msg):
        return jsonify({"error": "Nevažeći pristupni token."}), 401

    @app.errorhandler(413)
    def file_too_large(e):
        return jsonify({"error": "Fajl je prevelik (maksimalno 5 MB)."}), 413

    # Uvozimo modele da bi SQLAlchemy znao koje tabele treba da napravi
    from app.models import author_request, user, trail  # noqa: F401

    # Registracija Blueprint-ova (Član 1)
    from app.routes.admin import admin_bp
    from app.routes.auth import auth_bp
    from app.routes.users import users_bp
    from app.routes.trails import trails_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(trails_bp)

    
    # WebSocket događaji: uvoz registruje @socketio.on("connect") handler
    from app import sockets  
    
    # Imejl: rute zakazuju imejl preko ove funkcije, a šalje ga zaseban proces worker/email_worker.py
    from app.services.email_queue import enqueue_email
    app.extensions["enqueue_email"] = enqueue_email

    
    # Omiljene staze; uvoz rute uvozi i model Favorite, pa db.create_all() pravi tabelu favorites
    from app.routes.favorites import favorites_bp
    app.register_blueprint(favorites_bp)

    # Serviranje uploadovanih slika (profilne slike korisnika)
    @app.route("/uploads/<path:filename>", methods=["GET"])
    def uploaded_file(filename):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    # Kratka ruta za proveru da li Engine radi
    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok"}), 200

    return app
