from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from flask_jwt_extended import create_access_token, decode_token

from app import create_app
from app.extensions import db, socketio
from app.sockets import notify_admins_new_author_request

USERS = {
    1: SimpleNamespace(id=1, role="admin"),
    2: SimpleNamespace(id=2, role="planinar"),
}


@pytest.fixture
def app(monkeypatch):
    app = create_app({
        "TESTING": True,
        "SKIP_REDIS_INIT": True,
        "JWT_SECRET_KEY": "test-tajni-kljuc-koji-ima-vise-od-32-znaka",
    })
    redis = Mock()
    redis.blacklisted = set()
    redis.exists.side_effect = lambda key: int(key.split(":")[-1] in redis.blacklisted)
    app.extensions["redis"] = redis

    session = Mock()
    session.get.side_effect = lambda model, user_id: USERS.get(user_id)
    monkeypatch.setattr(db, "session", session)
    return app


def token_for(app, user_id):
    with app.app_context():
        return create_access_token(identity=str(user_id))


@pytest.mark.parametrize("auth", [None, {}, {"token": ""}, {"token": "nije-token"}, {"token": 123}])
def test_connection_without_valid_token_is_refused(app, auth):
    client = socketio.test_client(app, auth=auth)
    assert not client.is_connected()


def test_connection_for_missing_user_is_refused(app):
    client = socketio.test_client(app, auth={"token": token_for(app, 99)})
    assert not client.is_connected()


def test_blacklisted_token_is_refused(app):
    token = token_for(app, 1)
    with app.app_context():
        app.extensions["redis"].blacklisted.add(decode_token(token)["jti"])
    client = socketio.test_client(app, auth={"token": token})
    assert not client.is_connected()


def test_only_admins_receive_new_author_requests(app):
    admin = socketio.test_client(app, auth={"token": token_for(app, 1)})
    hiker = socketio.test_client(app, auth={"token": token_for(app, 2)})
    assert admin.is_connected() and hiker.is_connected()

    with app.app_context():
        notify_admins_new_author_request({"id": 7, "user_email": "pera@test.com", "status": "pending"})

    received = admin.get_received()
    assert [e["name"] for e in received] == ["admin_new_author_request"]
    assert received[0]["args"][0]["id"] == 7
    assert hiker.get_received() == []