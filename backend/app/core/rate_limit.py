"""Rate limiting structure.

Uses slowapi (in-memory by default, Redis-backed if REDIS_URL-style storage
is configured later) so the expensive endpoints — starting a research run,
and chat — can't be hammered. This is deliberately simple for v1; swapping
the storage backend for Redis in a multi-instance deployment is a one-line
change (`storage_uri=`).
"""
from __future__ import annotations

from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
