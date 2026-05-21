"""Cafe model compatibility module.

The SQLAlchemy models are currently defined in ``app.models.__init__``.
This module re-exports them for imports such as ``app.models.cafe``.
"""

from app.models import Cafe, Menu, ReviewAnalysisCache

__all__ = ["Cafe", "Menu", "ReviewAnalysisCache"]
