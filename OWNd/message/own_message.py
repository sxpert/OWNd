
from __future__ import annotations

from logging import Logger, getLogger

LOGGER: Logger = getLogger(__name__)

import re
from re import Pattern, Match
from collections.abc import Callable


class OWNMessage:

    #  *#*1##
    _ACK:             Pattern[str] = re.compile(r"^\*#\*1##$")  
    #  *#*0##
    _NACK:            Pattern[str] = re.compile(r"^\*#\*0##$")  
    #  *99*0##
    _COMMAND_SESSION: Pattern[str] = re.compile(r"^\*99\*0##$")  
    #  *99*1##
    _EVENT_SESSION:   Pattern[str] = re.compile(r"^\*99\*1##$")  
    #  *#123456789##
    _NONCE:           Pattern[str] = re.compile(r"^\*#(\d+)##$")  
    #  *98*SHA##
    _SHA:             Pattern[str] = re.compile(r"^\*98\*(\d)##$")  

    #  *WHO*WHAT*WHERE##
    _STATUS: Pattern[str] = re.compile(
        r"^\*(?P<who>\d+)"
        r"\*(?P<what>\d+)(?P<what_param>(?:#\d+)*)"
        r"\*(?P<where>\*|#?\d+)(?P<where_param>(?:#\d+)*)##$")  
    
    #  *#WHO*WHERE
    _STATUS_REQUEST: Pattern[str] = re.compile(r"^\*#(?P<who>\d+)\*(?P<where>#?\d+)(?P<where_param>(?:#\d+)*)##$")  

    #  *#WHO*WHERE*#DIMENSION*VAL1*VALn##
    _DIMENSION_WRITING: Pattern[str] = re.compile(
        r"^\*#(?P<who>\d+)"
        r"\*(?P<where>#?\d+)?(?P<where_param>(?:#\d+)*)?"
        r"\*#(?P<dimension>\d+)(?P<dimension_param>(?:#\d+)*)?(?P<dimension_value>(?:\*\d*)+)##$")  
    
    #  *#WHO*WHERE*DIMENSION##
    _DIMENSION_REQUEST: Pattern[str] = re.compile(r"^\*#(?P<who>\d+)\*(?P<where>#?\d+)?(?P<where_param>(?:#\d+)*)?\*(?P<dimension>\d+)##$")  
    
    #  *#WHO*WHERE*DIMENSION*VAL1*VALn##
    _DIMENSION_REQUEST_REPLY: Pattern[str] = re.compile(
        r"^\*#(?P<who>\d+)"
        r"\*(?P<where>#?\d+)?(?P<where_param>(?:#\d+)*)?"
        r"\*(?P<dimension>\d+)(?P<dimension_param>(?:#\d+)*)?(?P<dimension_value>(?:\*\d*)+)##$")  

    """ Base class for all OWN messages """

    _raw: str
    _human_readable_log: str
    _family: str
    _who: str
    _where: str
    _is_valid_message: bool

    def func_status(self: OWNMessage) -> None:
        self._is_valid_message = True
        self._match = self._STATUS.match(self._raw)
        self._family = "EVENT"
        self._message_type = "STATUS"
        self._who = int(self._match.group("who"))
        self._what = int(self._match.group("what"))
        if self._what == 1000:
            self._family = "COMMAND_TRANSLATION"
        self._what_param = self._match.group("what_param").split("#")
        del self._what_param[0]
        self._where = self._match.group("where")
        self._where_param = self._match.group("where_param").split("#")
        del self._where_param[0]
        self._dimension = None
        self._dimension_param = None
        self._dimension_value = None

    def func_status_request(self: OWNMessage) -> None:
        self._is_valid_message = True
        self._match = self._STATUS_REQUEST.match(self._raw)
        self._family = "REQUEST"
        self._message_type = "STATUS_REQUEST"
        self._who = int(self._match.group("who"))
        self._what = None
        self._what_param = None
        self._where = self._match.group("where")
        self._where_param = self._match.group("where_param").split("#")
        del self._where_param[0]
        self._dimension = None
        self._dimension_param = None
        self._dimension_value = None

    def func_dimension_writing(self: OWNMessage) -> None:
        self._is_valid_message = True
        self._match = self._DIMENSION_WRITING.match(self._raw)
        self._family = "COMMAND"
        self._message_type = "DIMENSION_WRITING"
        self._who = int(self._match.group("who"))
        self._what = None
        self._what_param = None
        self._where = self._match.group("where")
        self._where_param = self._match.group("where_param").split("#")
        del self._where_param[0]
        self._dimension = int(self._match.group("dimension"))
        self._dimension_param = self._match.group("dimension_param").split("#")
        del self._dimension_param[0]
        self._dimension_value = self._match.group("dimension_value").split("*")
        del self._dimension_value[0]

    def func_dimension_request(self: OWNMessage) -> None:
        self._is_valid_message = True
        self._match = self._DIMENSION_REQUEST.match(self._raw)
        self._family = "REQUEST"
        self._message_type = "DIMENSION_REQUEST"
        self._who = int(self._match.group("who"))
        self._what = None
        self._what_param = None
        self._where = self._match.group("where")
        self._where_param = self._match.group("where_param").split("#")
        del self._where_param[0]
        self._dimension = int(self._match.group("dimension"))
        self._dimension_param = None
        self._dimension_value = None

    def func_dimension_request_reply(self: OWNMessage) -> None:
        self._is_valid_message = True
        self._match = self._DIMENSION_REQUEST_REPLY.match(self._raw)
        self._family = "EVENT"
        self._message_type = "DIMENSION_REQUEST_REPLY"
        self._who = int(self._match.group("who"))
        self._what = None
        self._what_param = None
        self._where = self._match.group("where")
        self._where_param = self._match.group("where_param").split("#")
        del self._where_param[0]
        self._dimension = int(self._match.group("dimension"))
        self._dimension_param = self._match.group("dimension_param").split("#")
        del self._dimension_param[0]
        self._dimension_value = self._match.group("dimension_value").split("*")
        del self._dimension_value[0]

    _MESSAGE_TYPES: list[tuple[Pattern[str], Callable[[OWNMessage], None] ]] = [
        ( _STATUS,                  func_status, ), 
        ( _STATUS_REQUEST,          func_status_request, ),
        ( _DIMENSION_WRITING,       func_dimension_writing, ),
        ( _DIMENSION_REQUEST,       func_dimension_request, ),
        ( _DIMENSION_REQUEST_REPLY, func_dimension_request_reply, ),
    ]

    def __init__(self: OWNMessage, data: str) -> None:
        self._raw = data
        self._human_readable_log = self._raw
        self._family = ""
        self._who = ""
        self._where = ""
        self._is_valid_message = False
        self._dimension = None
        self._dimension_param = None
        self._dimension_value = None

        for _re, _func in OWNMessage._MESSAGE_TYPES:
            _m: Match[str] | None = _re.match(self._raw)
            if _m is not None:
                return _func(self)

    @classmethod
    def parse(cls, data: str) -> OWNMessage | None:
        if (
            cls._ACK.match(data)
            or cls._NACK.match(data)
            or cls._COMMAND_SESSION.match(data)
            or cls._EVENT_SESSION.match(data)
            or cls._NONCE.match(data)
            or cls._SHA.match(data)
        ):
            from .own_signaling import OWNSignaling
            return OWNSignaling(data)
        elif cls._STATUS.match(data) or cls._DIMENSION_REQUEST_REPLY.match(data):
            from .own_event import OWNEvent

            return OWNEvent.parse(data)
        elif (
            cls._STATUS_REQUEST.match(data)
            or cls._DIMENSION_REQUEST.match(data)
            or cls._DIMENSION_WRITING.match(data)
        ):
            from .own_command import OWNCommand
            return OWNCommand.parse(data)
        else:
            return None

    @property
    def is_event(self) -> bool:
        return self._family == "EVENT"

    @property
    def is_command(self) -> bool:
        return self._family == "COMMAND"

    @property
    def is_request(self) -> bool:
        return self._family == "REQUEST"

    @property
    def is_translation(self) -> bool:
        return self._family == "COMMAND_TRANSLATION"

    @property
    def is_valid(self) -> bool:
        return self._is_valid_message

    @property
    def who(self) -> int:
        """The 'who' ID of the subject of this message"""
        return self._who

    @property
    def where(self) -> str:
        """The 'where' ID of the subject of this message"""
        return self._where  # [1:] if self._where.startswith('#') else self._where

    @property
    def interface(self) -> str:
        """The 'where' parameter corresponding to the bus interface of the subject of this message"""
        return (
            self._where_param[1]
            if self._who in [1, 2, 15]
            and len(self._where_param) > 0
            and self._where_param[0] == "4"
            else None
        )

    @property
    def dimension(self) -> str:
        """The 'where' ID of the subject of this message"""
        return self._dimension

    @property
    def entity(self) -> str:
        """The ID of the subject of this message"""
        return self.unique_id

    @property
    def unique_id(self) -> str:
        """The ID of the subject of this message"""
        return (
            f"{self.who}-{self.where}#4#{self.interface}"
            if self.interface is not None
            else f"{self.who}-{self.where}"
        )

    @property
    def event_content(self) -> dict:
        _event = {
            "message": self._raw,
            "family": self._family.replace("_", " ").capitalize(),
            "type": self._message_type.replace("_", " ").capitalize(),
            "who": self._who,
        }
        if self._where:
            _event.update({"where": self._where})
        if self.interface:
            _event.update({"interface": self.interface})
            if self._where_param and len(self._where_param) > 2:
                _event.update({"where parameters": self._where_param[2:]})
        elif self._where_param:
            _event.update({"where parameters": self._where_param})
        if self._what:
            _event.update({"what": self._what})
        if self._what_param:
            _event.update({"what parameters": self._what_param})
        if self._dimension:
            _event.update({"dimension": self._dimension})
        if self._dimension_param:
            _event.update({"dimension parameters": self._dimension_param})
        if self._dimension_value:
            _event.update({"dimension values": self._dimension_value})

        return _event

    @property
    def human_readable_log(self) -> str:
        """A human readable log of the event"""
        return self._human_readable_log

    @property
    def _interface_log_text(self) -> str:
        return f" on interface {self.interface}" if self.interface is not None else ""

    @property
    def is_general(self) -> bool:
        if self.who == 1 or self.who == 2:
            if self._where == "0":
                return True
        else:
            return False

    @property
    def is_group(self) -> bool:
        if self.who == 1 or self.who == 2:
            if self._where.startswith("#"):
                return True
            else:
                return False
        else:
            return False

    @property
    def is_area(self) -> bool:
        if self.who == 1 or self.who == 2:
            try:
                if (
                    self._where == "00"
                    or self._where == "100"
                    or (
                        len(self._where) == 1
                        and int(self._where) > 0
                        and int(self._where) < 10
                    )
                ):
                    return True
                else:
                    return False
            except ValueError:
                return False
        else:
            return False

    @property
    def group(self) -> int:
        if self.is_group:
            return int(self._where[1:])
        else:
            return None

    @property
    def area(self) -> int:
        if self.is_area:
            return 10 if self._where == "100" else int(self._where)
        else:
            return None

    def __repr__(self) -> str:
        return self._raw

    def __str__(self) -> str:
        return self._raw

