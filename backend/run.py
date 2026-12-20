from app import create_app
from app.extensions import db, socketio

app = create_app()

# Kreira tabele u MySQL bazi ako još ne postoje
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    # socketio.run umesto app.run: pokreće isti Flask server, ali sa podrškom za WebSocket.
    socketio.run(app, host="0.0.0.0", port=5000, debug=True, allow_unsafe_werkzeug=True)