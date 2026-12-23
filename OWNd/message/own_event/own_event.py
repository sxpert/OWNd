from __future__ import annotations

from logging import Logger, getLogger
logger: Logger = getLogger(__name__)

import re

from ..own_message import OWNMessage


class OWNEvent(OWNMessage):
    """
    This class is a subclass of messages.
    All messages received during an event session are events.
    Dividing this in a subclass provides better clarity
    """

    WHO: int | None = None

    @staticmethod
    def parse(data: str) -> OWNEvent | None:
        message = OWNMessage.parse(data)
        if not isinstance(message, OWNEvent) or not message.is_valid:
            return None
        return message