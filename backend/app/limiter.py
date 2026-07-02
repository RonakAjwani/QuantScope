"""
QuantScope — Rate Limiting Configuration

Centralised slowapi limiter instance. Imported by main.py (to register
the middleware) and by individual routers (to apply per-endpoint limits).

Extracted to its own module to avoid circular imports between
main.py and routers.
"""

from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
