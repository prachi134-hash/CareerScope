import time
from functools import wraps

from flask import Response, request

from app.db import fetch_all

TTL = 600
VERSION_CHECK_INTERVAL = 10

_store = {}
_data_version = None
_last_version_check = 0.0


def _refresh_version():
    global _data_version, _last_version_check

    now = time.monotonic()

    if (
        _data_version is None
        or now - _last_version_check >= VERSION_CHECK_INTERVAL
    ):
        version = fetch_all(
            """
            SELECT COALESCE(MAX(id), 0) AS v
            FROM pipeline_runs
            WHERE status = 'success'
            """
        )[0]["v"]

        if version != _data_version:
            _store.clear()
            _data_version = version

        _last_version_check = now

    return _data_version


def cached_json(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        _refresh_version()

        key = (request.path, request.query_string)
        now = time.monotonic()

        hit = _store.get(key)

        if hit and hit["expires"] > now:
            return Response(
                hit["body"],
                status=hit["status"],
                content_type=hit["content_type"],
            )

        response = view(*args, **kwargs)

        if response.status_code != 200:
            return response

        response = Response.force_type(response, request.environ)

        _store[key] = {
            "body": response.get_data(),
            "status": response.status_code,
            "content_type": response.content_type,
            "expires": now + TTL,
        }

        return response

    return wrapper
