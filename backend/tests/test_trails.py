import pytest
from app.routes.trails import validated_trail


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

