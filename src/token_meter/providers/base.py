from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from token_meter.models import ProviderCapabilities, UsageSnapshot


class UsageProvider(ABC):
    id: str
    display_name: str

    @abstractmethod
    def capabilities(self) -> ProviderCapabilities:
        """Describe supported collection without probing accounts or the network."""

    @abstractmethod
    def collect_usage(self) -> UsageSnapshot:
        """Collect locally available usage without accessing prompt content."""

    @staticmethod
    def newest_file(root: Path, pattern: str) -> Path | None:
        if not root.is_dir():
            return None
        try:
            files = (path for path in root.rglob(pattern) if path.is_file())
            return max(files, key=lambda path: path.stat().st_mtime, default=None)
        except OSError:
            return None
