from datetime import datetime, timezone


def utcnow() -> datetime:
    """Naive UTC datetime - a drop-in replacement for the deprecated datetime.utcnow().

    Kept naive (no tzinfo) rather than switching to full timezone-aware datetimes,
    since every existing DateTime column and every comparison in this codebase already
    assumes naive-but-UTC. Introducing aware datetimes only in some places would risk
    "can't compare naive and aware datetime" errors at the boundary; this keeps the
    existing convention while just fixing the deprecated call itself.
    """
    return datetime.now(timezone.utc).replace(tzinfo=None)
