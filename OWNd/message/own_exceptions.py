from __future__ import annotations

class InvalidSHAVersion(RuntimeError):
    pass


class InvalidMessageError(ValueError):
    """Raised when a raw message matches no known OWn message type."""

    def __init__(self, raw: str) -> None:
        super().__init__(f"Invalid OWn message: '{raw}'")
        self.raw = raw