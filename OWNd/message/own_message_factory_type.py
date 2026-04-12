from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from re import Match
    from .own_message import OWNMessage

class OWNMsgFactory:
    @classmethod
    def factory(cls: type[OWNMsgFactory], data: str, match: Match[str]) -> OWNMessage | None:
        pass
