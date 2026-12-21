import copy
import threading
import time
from typing import Any

_lock = threading.Lock()
_store: dict[tuple[int, str], tuple[float, Any]] = {}


# Return a non-expired cached value scoped to the given MongoDB database instance.
def cache_get(db: Any, key: str) -> Any | None:
    db_id = id(db)
    now = time.monotonic()
    with _lock:
        entry = _store.get((db_id, key))
        if not entry:
            return None
        expires_at, value = entry
        if expires_at < now:
            _store.pop((db_id, key), None)
            return None
        return copy.deepcopy(value)


# Store a deep-copied cached value for a MongoDB database instance until ttl_seconds elapses.
def cache_set(db: Any, key: str, value: Any, ttl_seconds: float = 45.0) -> Any:
    db_id = id(db)
    with _lock:
        _store[(db_id, key)] = (time.monotonic() + ttl_seconds, copy.deepcopy(value))
    return value


# Invalidate cached read entries for the given database instance after any write mutation.
def invalidate_db_cache(db: Any, prefix: str = "") -> None:
    db_id = id(db)
    with _lock:
        keys = [k for k in _store if k[0] == db_id and (not prefix or k[1].startswith(prefix))]
        for k in keys:
            _store.pop(k, None)
