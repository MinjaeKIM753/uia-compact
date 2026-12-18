"""Shrink a Windows UI Automation tree into a short numbered list an LLM can act on."""

from .compact import Compact, Options, compact, naive

__all__ = ["compact", "naive", "Compact", "Options"]
__version__ = "0.1.0"
