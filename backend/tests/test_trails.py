import pytest
from unittest.mock import Mock
from flask import Flask
from redis.exceptions import RedisError
from app.routes.trails import validated_trail
from app.services.trail_cache import cached_list, invalidate_trail_lists, POPULAR_KEY, AUTHORS_KEY


@pytest.fixture
def valid_trail():
    return {
        "name": "Uspon na Midžor", "massif": "Stara planina", "trail_type": "uspon",
        "length_km": 12.5, "elevation_gain_m": 800, "summit_elevation_m": 2169,
        "latitude": 43.38, "longitude": 22.68, "season": "leto",
        "time_of_day": "jutro", "duration_minutes": 240, "difficulty": "srednja",
        "group_size": 8, "equipment": "Obuća", "route_description": "1. Polazak",
        "tags": ["Markirana staza"],
    }


def test_valid_trail(valid_trail):
    result = validated_trail(valid_trail)
    assert result["latitude"] == 43.38
    assert result["duration_minutes"] == 240
    assert result["tags"] == ["Markirana staza"]


@pytest.mark.parametrize("field,value", [
    ("name", ""), ("latitude", 91), ("longitude", -181), ("length_km", 0),
    ("duration_minutes", 1.5), ("difficulty", "nepoznata"), ("tags", "{}"),
    ("latitude", "nan"), ("group_size", None),
])
def test_invalid_trail(valid_trail, field, value):
    valid_trail[field] = value
    with pytest.raises(ValueError):
        validated_trail(valid_trail)


def test_form_tags(valid_trail):
    valid_trail["tags"] = '["Izvor vode"]'
    assert validated_trail(valid_trail)["tags"] == ["Izvor vode"]


def test_cache_hit():
    app = Flask(__name__)
    redis = Mock()
    redis.get.return_value = '[{"id": 1}]'
    app.extensions["redis"] = redis
    build = Mock()
    with app.app_context():
        assert cached_list(POPULAR_KEY, build) == [{"id": 1}]
    build.assert_not_called()


def test_cache_unavailable_still_builds():
    app = Flask(__name__)
    redis = Mock()
    redis.get.side_effect = RedisError()
    redis.setex.side_effect = RedisError()
    app.extensions["redis"] = redis
    with app.app_context():
        assert cached_list(POPULAR_KEY, lambda: [1]) == [1]


def test_invalidation():
    app = Flask(__name__)
    redis = Mock()
    app.extensions["redis"] = redis
    with app.app_context():
        invalidate_trail_lists()
    redis.delete.assert_called_once_with(POPULAR_KEY, AUTHORS_KEY)
