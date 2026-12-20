import json
import smtplib
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "worker"))
import email_worker  


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(email_worker.time, "sleep", lambda seconds: None)


def test_parse_valid_message():
    data = email_worker.parse_message('{"to": "a@test.com", "subject": "S", "body": "B"}')
    assert data["to"] == "a@test.com"
    assert data["attempts"] == 0


@pytest.mark.parametrize("raw", ["nije json", "[]", '{"subject": "S"}', '{"to": "", "subject": "S"}', '{"to": "a@test.com"}'])
def test_parse_invalid_message(raw):
    assert email_worker.parse_message(raw) is None


def test_successful_send_is_not_requeued(monkeypatch):
    sent = Mock()
    monkeypatch.setattr(email_worker, "send_email", sent)
    redis = Mock()
    email_worker.process_one(redis, '{"to": "a@test.com", "subject": "S", "body": "B"}')
    sent.assert_called_once_with("a@test.com", "S", "B")
    redis.rpush.assert_not_called()


def test_failed_send_is_requeued_with_attempt_count(monkeypatch):
    monkeypatch.setattr(email_worker, "send_email", Mock(side_effect=smtplib.SMTPException("pad")))
    redis = Mock()
    email_worker.process_one(redis, '{"to": "a@test.com", "subject": "S", "body": "B"}')
    key, raw = redis.rpush.call_args.args
    assert key == email_worker.EMAIL_QUEUE_KEY
    assert json.loads(raw)["attempts"] == 1


def test_gives_up_after_max_attempts(monkeypatch):
    monkeypatch.setattr(email_worker, "send_email", Mock(side_effect=OSError("SMTP ne radi")))
    redis = Mock()
    last_try = email_worker.MAX_ATTEMPTS - 1
    email_worker.process_one(redis, json.dumps({"to": "a@test.com", "subject": "S", "attempts": last_try}))
    redis.rpush.assert_not_called()


def test_invalid_message_is_skipped(monkeypatch):
    sent = Mock()
    monkeypatch.setattr(email_worker, "send_email", sent)
    redis = Mock()
    email_worker.process_one(redis, "nije json")
    sent.assert_not_called()
    redis.rpush.assert_not_called()