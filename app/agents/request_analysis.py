"""Request analysis agent compatibility module.

Agent classes currently live in ``app.agents.__init__``. Re-export the request
analysis agent here for imports such as ``app.agents.request_analysis``.
"""

from app.agents import RequestAnalysisAgent

__all__ = ["RequestAnalysisAgent"]
