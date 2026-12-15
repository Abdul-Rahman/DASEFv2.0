from datetime import datetime, timezone
from threading import Lock

_events = []
_lock = Lock()

def record(event_type: str, **details):
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event_type,
        **details,
    }
    with _lock:
        _events.append(event)
    return event

def get_events():
    with _lock:
        return list(_events)

def clear_events():
    with _lock:
        _events.clear()
