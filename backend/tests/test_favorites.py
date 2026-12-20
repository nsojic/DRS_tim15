from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from flask_jwt_extended import create_access_token

from app import create_app
from app.extensions import db
from app.models.favorite import Favorite
from app.models.trail import Trail
from app.models.user import User

USER = SimpleNamespace(id=5, role="planinar")
TRAIL = SimpleNamespace(id=10, to_dict=lambda: {"id": 10, "name": "Midžor"})


@pytest.fixture
def ctx(monkeypatch):
    """Flask aplikacija sa lažnim Redis-om i lažnom bazom (bez MySQL-a)."""
    app = create_app({
        "TESTING": True,
        "SKIP_REDIS_INIT": True,
        "JWT_SECRET_KEY": "test-tajni-kljuc-koji-ima-vise-od-32-znaka",
    })
    redis = Mock()
    redis.exists.return_value = 0  # nijedan token nije na crnoj listi
    app.extensions["redis"] = redis

    objects = {(User, USER.id): USER, (Trail, TRAIL.id): TRAIL}
    session = Mock()
    session.get.side_effect = lambda model, object_id: objects.get((model, object_id))
    monkeypatch.setattr(db, "session", session)

    query = Mock()
    monkeypatch.setattr(Favorite, "query", query)

    with app.app_context():
        token = create_access_token(identity=str(USER.id))
    client = app.test_client()
    headers = {"Authorization": f"Bearer {token}"}
    return SimpleNamespace(client=client, headers=headers, session=session, query=query)


def test_requires_login(ctx):
    assert ctx.client.get("/api/favorites").status_code == 401
    assert ctx.client.post("/api/trails/10/favorite").status_code == 401


def test_unknown_trail_returns_404(ctx):
    for method in ("get", "post", "delete"):
        response = getattr(ctx.client, method)("/api/trails/999/favorite", headers=ctx.headers)
        assert response.status_code == 404


def test_add_favorite(ctx):
    ctx.query.filter_by.return_value.first.return_value = None
    response = ctx.client.post("/api/trails/10/favorite", headers=ctx.headers)
    assert response.status_code == 201
    assert response.get_json()["is_favorite"] is True
    added = ctx.session.add.call_args.args[0]
    assert (added.user_id, added.trail_id) == (USER.id, TRAIL.id)
    ctx.session.commit.assert_called_once()


def test_add_existing_favorite_does_not_duplicate(ctx):
    ctx.query.filter_by.return_value.first.return_value = Mock()
    response = ctx.client.post("/api/trails/10/favorite", headers=ctx.headers)
    assert response.status_code == 200
    ctx.session.add.assert_not_called()


def test_remove_favorite(ctx):
    existing = Mock()
    ctx.query.filter_by.return_value.first.return_value = existing
    response = ctx.client.delete("/api/trails/10/favorite", headers=ctx.headers)
    assert response.status_code == 200
    assert response.get_json()["is_favorite"] is False
    ctx.session.delete.assert_called_once_with(existing)


def test_remove_missing_favorite_is_ok(ctx):
    ctx.query.filter_by.return_value.first.return_value = None
    response = ctx.client.delete("/api/trails/10/favorite", headers=ctx.headers)
    assert response.status_code == 200
    ctx.session.delete.assert_not_called()


def test_favorite_status(ctx):
    ctx.query.filter_by.return_value.first.return_value = Mock()
    response = ctx.client.get("/api/trails/10/favorite", headers=ctx.headers)
    assert response.get_json() == {"is_favorite": True}


def test_list_favorites(ctx):
    ctx.query.filter_by.return_value.order_by.return_value.all.return_value = [
        SimpleNamespace(trail=TRAIL),
        SimpleNamespace(trail=None),  # staza obrisana u međuvremenu -> preskače se
    ]
    response = ctx.client.get("/api/favorites", headers=ctx.headers)
    assert response.status_code == 200
    assert response.get_json() == {"trails": [{"id": 10, "name": "Midžor"}]}
    ctx.query.filter_by.assert_called_with(user_id=USER.id)