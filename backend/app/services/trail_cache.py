import json
import os

from flask import current_app
from redis.exceptions import RedisError

POPULAR_KEY = "trails:popular:v1"
AUTHORS_KEY = "authors:top:v1"


def cached_list(key, build):
    client = current_app.extensions.get("redis")
    if client:
        try:
            value = client.get(key)
            if value:
                return json.loads(value)
        except (RedisError, ValueError):
            current_app.logger.warning("Keš trenutno nije dostupan.")
    result = build()
    if client:
        try:
            ttl = int(os.getenv("TRAIL_CACHE_TTL_SECONDS", "300"))
            client.setex(key, ttl, json.dumps(result))
        except RedisError:
            current_app.logger.warning("Upis u keš nije uspeo.")
    return result


def invalidate_trail_lists():
    client = current_app.extensions.get("redis")
    if client:
        try:
            client.delete(POPULAR_KEY, AUTHORS_KEY)
        except RedisError:
            current_app.logger.warning("Invalidacija keša nije uspela.")


def invalidate_forecast(latitude, longitude):
    client = current_app.extensions.get("redis")
    if client:
        keys = [f"weather:{kind}:{latitude:.2f}:{longitude:.2f}" for kind in ("forecast", "backup")]
        try:
            client.delete(*keys)
        except RedisError:
            current_app.logger.warning("Invalidacija prognoze nije uspela.")
