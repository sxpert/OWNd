from __future__ import annotations

from logging import Logger, getLogger
logger: Logger = getLogger(__name__)

from re import Match

from .own_message import OWNMessage
from .own_exceptions import InvalidSHAVersion

class OWNSignaling(OWNMessage):
    """
    This class is a subclass of messages.
    It is dedicated to signaling messages such as ACK or Authentication negotiation
    """
    _nonce: str | None
    _sha_version: str | None

    def __init__(self: OWNSignaling, data: str) -> None:
        from .own_message_regexp import MSG_RE_ACK
        
        self._raw = data
        self._family = ""
        self._type = "UNKNOWN"
        self._human_readable_log = data
        self._nonce = None
        self._sha_version = None
        self._is_valid_message = True

        # test specifically for ack
        _m = MSG_RE_ACK.match(data)
        if _m is not None:
            self._family = 'SIGNALING'
            self._type = 'ACK'
            self._human_readable_log = 'ACK.'
            self._match = _m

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
            _os._sha_version = _os._group_dict['sha_type']
            if _os._sha_version == '1':
                _os._type = 'SHA-1'
            elif _os._sha_version == '2':
                _os._type = 'SHA-256'
            else:
                raise InvalidSHAVersion(f"UNSUPPORTED SHA VERSION '{_os._sha_version}'")
            _os._human_readable_log = f"{_os._type} challenge received."
        return _os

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
    def nonce(self: OWNSignaling) -> str:
        """Return the authentication nonce IF the message is a nonce message"""
        if (self._type == "NONCE") and (self._nonce is not None):
            return self._nonce
        raise ValueError(f"Missing nonce value")

    @property
    def sha_version(self: OWNSignaling) -> str | None:
        """Return the authentication SHA version IF the message is a SHA challenge message"""
        return self._sha_version
