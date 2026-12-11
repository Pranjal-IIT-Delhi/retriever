"""retriever: a research agent whose every sentence links to a verified, highlighted quote."""

from .config import Settings, load_settings
from .models import Report
from .pipeline import ResearchPipeline, research

__all__ = ["Report", "ResearchPipeline", "Settings", "load_settings", "research"]
__version__ = "0.2.0"
