"""Data provenance verification engine.

Every authoritative claim in the prediction system must trace to a
source_id registered in data/provenance/manifest.json.

No source_id → no authoritative claim.
If source status is not 'verified', the system must NOT display 'Official'.
"""

import json
import hashlib
import os
from typing import Optional
from dataclasses import dataclass, field


MANIFEST_PATH = os.path.join(os.path.dirname(__file__), "provenance", "manifest.json")
VERIFIED_STATUSES = {"verified", "VERIFIED"}
PENDING_STATUSES = {"PENDING_VERIFICATION", "LOADED_FROM_PDF_PIPELINE"}


@dataclass
class SourceRecord:
    source_id: str
    authority: str
    document_title: str
    academic_year: str
    status: str
    published_at: Optional[str] = None
    retrieved_at: Optional[str] = None
    source_url: Optional[str] = None
    sha256: Optional[str] = None
    notes: str = ""

    @property
    def is_verified(self) -> bool:
        return self.status in VERIFIED_STATUSES

    @property
    def is_pending(self) -> bool:
        return self.status in PENDING_STATUSES

    def display_status(self) -> str:
        if self.is_verified:
            return f"Verified — {self.retrieved_at or 'date unknown'}"
        return f"Pending verification ({self.status})"


class ProvenanceRegistry:
    """Authoritative source registry. Load once, query everywhere."""

    def __init__(self, manifest_path: str = MANIFEST_PATH):
        self._records: dict[str, SourceRecord] = {}
        self._load(manifest_path)

    def _load(self, path: str) -> None:
        with open(path, "r") as f:
            manifest = json.load(f)
        for s in manifest.get("sources", []):
            record = SourceRecord(**{k: v for k, v in s.items()})
            self._records[record.source_id] = record

    def get(self, source_id: str) -> SourceRecord:
        if source_id not in self._records:
            raise KeyError(f"Source ID '{source_id}' not found in provenance manifest. "
                           f"Register it before making authoritative claims.")
        return self._records[source_id]

    def require_verified(self, source_id: str) -> SourceRecord:
        """Raise if the source is not fully verified. Use before encoding official rules."""
        record = self.get(source_id)
        if not record.is_verified:
            raise ProvenanceError(
                f"Source '{source_id}' is not verified (status: {record.status}). "
                f"Obtain the official document, confirm SHA-256, and update the manifest before encoding rules from this source."
            )
        return record

    def site_verification_badge(self) -> str:
        """Return an honest UI badge string based on actual verification status."""
        verified = [r for r in self._records.values() if r.is_verified]
        pending = [r for r in self._records.values() if r.is_pending]
        if not pending:
            return "✅ All data sources verified"
        if verified:
            return f"⚠️ {len(verified)} source(s) verified, {len(pending)} pending verification"
        return "⚠️ Data sources pending official verification"

    def verify_file_sha256(self, source_id: str, filepath: str) -> bool:
        """Verify a local file's SHA-256 matches the manifest record."""
        record = self.get(source_id)
        if not record.sha256:
            return False  # Cannot verify — no hash stored
        h = hashlib.sha256()
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                h.update(chunk)
        return h.hexdigest() == record.sha256


class ProvenanceError(Exception):
    """Raised when a data claim lacks required authoritative provenance."""
    pass


# Module-level singleton — import and use directly
_registry: Optional[ProvenanceRegistry] = None


def get_registry() -> ProvenanceRegistry:
    global _registry
    if _registry is None:
        _registry = ProvenanceRegistry()
    return _registry
