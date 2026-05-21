"""API router compatibility module.

The FastAPI router is currently defined in ``app.api.__init__``.
This module re-exports it for imports such as ``app.api.router``.
"""

from app.api import router

__all__ = ["router"]
