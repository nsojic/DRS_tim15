from app import create_app
from app.extensions import db

app = create_app()

# Kreira tabele u MySQL bazi ako još ne postoje
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    # host="0.0.0.0" omogućava pristup i sa drugih računara u mreži i iz Docker-a
    app.run(host="0.0.0.0", port=5000, debug=True)