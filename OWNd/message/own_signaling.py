from __future__ import annotations

from logging import Logger, getLogger
logger: Logger = getLogger(__name__)

from re import Match

from .own_message import OWNMessage

class OWNSignaling(OWNMessage):
    """
    This class is a subclass of messages.
    It is dedicated to signaling messages such as ACK or Authentication negotiation
    """
    _nonce: str | None
    _sha_version: str | None

    def __init__(self: OWNSignaling, data: str) -> None:
        self._raw = data
        self._family = ""
        self._type = "UNKNOWN"
        self._human_readable_log = data
        self._nonce = None
        self._sha_version = None

    #----------------------------------------------------------------------------------------------
    #
    # constructors used by the factory
    #
    #----------------------------------------------------------------------------------------------

    @classmethod
    def _create(cls: type[OWNSignaling], 
                data: str, 
                frame_type: str, 
                human_log: str,
                match: Match[str]) -> OWNSignaling:
        _os: OWNSignaling = cls(data)
        _os._family = "SIGNALING"
        _os._type = frame_type
        _os._human_readable_log = human_log
        _os._match = match
        _os._group_dict = match.groupdict()
        return _os

    @classmethod
    def own_sig_ack(cls: type[OWNSignaling], data: str, match: Match[str]) -> OWNSignaling:
        return cls._create(data, "ACK", "ACK.", match)
    
    @classmethod
    def own_sig_nack(cls: type[OWNSignaling], data: str, match: Match[str]) -> OWNSignaling:
        return cls._create(data, "NACK", "NACK.", match)

    @classmethod
    def own_sig_nonce(cls: type[OWNSignaling], data: str, match: Match[str]) -> OWNSignaling:
        _os: OWNSignaling = cls._create(data, "NONCE", "", match)
        if _os._group_dict:
            _os._nonce = _os._group_dict['nonce']
            _os._human_readable_log = f"Nonce challenge received: {_os._nonce}."
        return _os

    @classmethod
    def own_sig_sha(cls: type[OWNSignaling], data: str, match: Match[str]) -> OWNSignaling:
        _os: OWNSignaling = cls._create(data, "NONCE", "", match)
        if _os._group_dict:
            logger.info(f"sha {_os._group_dict}")
        return _os
        # if self._SHA.match(self._raw):
        #     self._match = self._SHA.match(self._raw)
        #     self._family = "SIGNALING"
        #     self._type = f"SHA{'-1' if self._match.group(1) == '1' else '-256'}"
        #     self._human_readable_log = f"SHA{'-1' if self._match.group(1) == '1' else '-256'} challenge received."  # pylint: disable=line-too-long

    @classmethod
    def own_sig_command_session(cls: type[OWNSignaling], data: str, match: Match[str]) -> OWNSignaling:
        return cls._create(data, "COMMAND_SESSION", "Command session requested.", match)

    @classmethod
    def own_sig_event_session(cls: type[OWNSignaling], data: str, match: Match[str]) -> OWNSignaling:
        return cls._create(data, "EVENT_SESSION", "Event session requested.", match)

    #----------------------------------------------------------------------------------------------
    #
    # type check
    #
    #----------------------------------------------------------------------------------------------

    def is_ack(self: OWNSignaling) -> bool:
        return self._type == "ACK"

    def is_nack(self: OWNSignaling) -> bool:
        return self._type == "NACK"

    def is_nonce(self: OWNSignaling) -> bool:
        return self._type == "NONCE"

    def is_sha(self: OWNSignaling) -> bool:
        return self._type == "SHA-1" or self._type == "SHA-256"

    def is_sha_1(self: OWNSignaling) -> bool:
        return self._type == "SHA-1"

    def is_sha_256(self: OWNSignaling) -> bool:
        return self._type == "SHA-256"

    #----------------------------------------------------------------------------------------------
    #
    # properties
    #
    #----------------------------------------------------------------------------------------------

    @property
    def nonce(self: OWNSignaling) -> str | None:
        """Return the authentication nonce IF the message is a nonce message"""
        return self._nonce
        if self.is_nonce:  # pylint: disable=using-constant-test
            return self._match.group(1)
        else:
            return None

    @property
    def sha_version(self: OWNSignaling) -> str | None:
        """Return the authentication SHA version IF the message is a SHA challenge message"""
        return self._sha_version
        # if self.is_sha:  # pylint: disable=using-constant-test
        #     return self._match.group(1)
        # else:
        #     return None
