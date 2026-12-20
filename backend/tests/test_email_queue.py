import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from flask import Flask
from redis.exceptions import RedisError

from app.services.email_queue import EMAIL_QUEUE_KEY, enqueue_email, notify_author_request_decision


@pytest.fixture
def app_with_redis():
    app = Flask(__name__)
    redis = Mock()
    app.extensions["redis"] = redis
    return app, redis


def make_request(status, reason=None):
    user = SimpleNamespace(first_name="Pera", last_name="Perić", email="pera@test.com")
    return SimpleNamespace(id=1, status=status, rejection_reason=reason, user=user)


def test_enqueue_pushes_json_to_queue(app_with_redis):
    app, redis = app_with_redis
    with app.app_context():
        enqueue_email(to="pera@test.com", subject="Naslov", body="Tekst")
    key, raw = redis.rpush.call_args.args
    assert key == EMAIL_QUEUE_KEY
    assert json.loads(raw) == {"to": "pera@test.com", "subject": "Naslov", "body": "Tekst"}


@pytest.mark.parametrize("to", ["", None])
def test_enqueue_rejects_empty_recipient(app_with_redis, to):
    app, redis = app_with_redis
    with app.app_context(), pytest.raises(ValueError):
        enqueue_email(to=to, subject="Naslov", body="Tekst")
    redis.rpush.assert_not_called()


def test_approved_request_email(app_with_redis):
    app, redis = app_with_redis
    with app.app_context():
        notify_author_request_decision(make_request("approved"))
    message = json.loads(redis.rpush.call_args.args[1])
    assert message["to"] == "pera@test.com"
    assert "odobren" in message["subject"]


def test_rejected_request_email_contains_reason(app_with_redis):
    app, redis = app_with_redis
    with app.app_context():
        notify_author_request_decision(make_request("rejected", "Nedovoljno iskustva"))
    message = json.loads(redis.rpush.call_args.args[1])
    assert "odbijen" in message["subject"]
    assert "Razlog: Nedovoljno iskustva" in message["body"]


def test_redis_error_does_not_break_admin_decision(app_with_redis):
    app, redis = app_with_redis
    redis.rpush.side_effect = RedisError()
    with app.app_context():
        notify_author_request_decision(make_request("approved"))


def test_request_without_user_is_skipped(app_with_redis):
    app, redis = app_with_redis
    with app.app_context():
        notify_author_request_decision(SimpleNamespace(id=1, status="approved", rejection_reason=None, user=None))
    redis.rpush.assert_not_called()