from __future__ import annotations

from logging import Logger, getLogger
logger: Logger = getLogger(__name__)

from .own_message import OWNMessage

class OWNSignaling(OWNMessage):
    """
    This class is a subclass of messages.
    It is dedicated to signaling messages such as ACK or Authentication negotiation
    """

    def __init__(self, data):  # pylint: disable=super-init-not-called
        logger.critical(f"{self.__class__.__name__}({data})")
        self._raw = data
        self._family = None
        self._type = "UNKNOWN"
        self._human_readable_log = data

        if self._ACK.match(self._raw):
            self._match = self._ACK.match(self._raw)
            self._family = "SIGNALING"
            self._type = "ACK"
            self._human_readable_log = "ACK."
        elif self._NACK.match(self._raw):
            self._match = self._NACK.match(self._raw)
            self._family = "SIGNALING"
            self._type = "NACK"
            self._human_readable_log = "NACK."
        elif self._NONCE.match(self._raw):
            self._match = self._NONCE.match(self._raw)
            self._family = "SIGNALING"
            self._type = "NONCE"
            self._human_readable_log = (
                f"Nonce challenge received: {self._match.group(1)}."
            )
        elif self._SHA.match(self._raw):
            self._match = self._SHA.match(self._raw)
            self._family = "SIGNALING"
            self._type = f"SHA{'-1' if self._match.group(1) == '1' else '-256'}"
            self._human_readable_log = f"SHA{'-1' if self._match.group(1) == '1' else '-256'} challenge received."  # pylint: disable=line-too-long
        elif self._COMMAND_SESSION.match(self._raw):
            self._match = self._COMMAND_SESSION.match(self._raw)
            self._family = "SIGNALING"
            self._type = "COMMAND_SESSION"
            self._human_readable_log = "Command session requested."
        elif self._EVENT_SESSION.match(self._raw):
            self._match = self._EVENT_SESSION.match(self._raw)
            self._family = "SIGNALING"
            self._type = "EVENT_SESSION"
            self._human_readable_log = "Event session requested."

    @property
    def nonce(self):
        """Return the authentication nonce IF the message is a nonce message"""
        if self.is_nonce:  # pylint: disable=using-constant-test
            return self._match.group(1)
        else:
            return None

    @property
    def sha_version(self):
        """Return the authentication SHA version IF the message is a SHA challenge message"""
        if self.is_sha:  # pylint: disable=using-constant-test
            return self._match.group(1)
        else:
            return None

    def is_ack(self) -> bool:
        return self._type == "ACK"

    def is_nack(self) -> bool:
        return self._type == "NACK"

    def is_nonce(self) -> bool:
        return self._type == "NONCE"

    def is_sha(self) -> bool:
        return self._type == "SHA-1" or self._type == "SHA-256"

    def is_sha_1(self) -> bool:
        return self._type == "SHA-1"

    def is_sha_256(self) -> bool:
        return self._type == "SHA-256"
