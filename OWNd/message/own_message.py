
from __future__ import annotations

from logging import Logger, getLogger

LOGGER: Logger = getLogger(__name__)

from re import Pattern, Match
from collections.abc import Callable

from .own_exceptions import InvalidMessageError
from .own_message_regexp import (
    MSG_RE_STATUS,
    MSG_RE_STATUS_REQUEST,
    MSG_RE_DIMENSION_WRITING,
    MSG_RE_DIMENSION_REQUEST,
    MSG_RE_DIMENSION_REQUEST_REPLY,
)


class OWNMessage:

    """ Base class for all OWN messages """

    _raw: str
    _match: Match[str] | None
    _group_dict: dict[str, str] | None
    
    _human_readable_log: str
    
    _who: int | None
    _what: str | int | None
    _what_param: list[str] | None
    _where: str | None
    WHERE_AREAS: list[str] = [ '00', '1', '2', '3', '4', '5', '6', '7', '8', '9', '100' ]
    _where_param: list[str] | None
    _dimension: int | None
    _dimension_param: list[str] | None
    _dimension_value: list[str] | None

    _family: str
    _is_valid_message: bool

    #==============================================================================================
    #
    #
    #
    #==============================================================================================

    def _group(self: OWNMessage, group_name: str) -> str | None:
        # cache group_dict for later use
        if self._group_dict is None:
            if self._match is None:
                return None
            _gd: dict[str, str] = self._match.groupdict()
            self._group_dict = _gd

        _s: str | None = self._group_dict.get(group_name, None)
        return _s
    
    def _parse_who(self: OWNMessage) -> None:
        s_who: str | None = self._group('who')
        if s_who is not None and s_who.isnumeric():
            self._who = int(s_who)
            return
        raise ValueError(f"'{self._raw}' WHO '{s_who}'")

    def _parse_what(self: OWNMessage) -> None:
        s_what: str | None = self._group('what')
        if s_what is not None:
            if s_what.isnumeric():
                self._what = int(s_what)
            else:
                self._what = s_what
            return
        raise ValueError(f"'{self._raw}' WHAT '{s_what}'")

    def _parse_what_param(self: OWNMessage) -> None:
        s_what_param: str | None = self._group('what_param')
        if s_what_param is not None:
            l_what_param: list[str] = s_what_param.split('#')
            self._what_param = l_what_param[1:]
            return
        raise ValueError(f"'{self._raw}' WHAT_PARAM '{s_what_param}'")

    def _parse_where(self: OWNMessage) -> None:
        s_where: str | None = self._group('where')
        if s_where is not None:
            self._where = s_where
            return
        raise ValueError(f"'{self._raw}' WHERE '{s_where}'")

    def _parse_where_param(self: OWNMessage) -> None:
        s_where_param: str | None = self._group('where_param')
        if s_where_param is not None:
            l_where_param: list[str] = s_where_param.split('#')
            self._where_param = l_where_param[1:]
            return
        raise ValueError(f"{self._raw}' WHERE_PARAM '{s_where_param}'")

    def _parse_dimension(self: OWNMessage) -> None:
        s_dimension: str | None = self._group('dimension')
        if s_dimension is not None and s_dimension.isnumeric():
            self._dimension = int(s_dimension)
            return
        raise ValueError(f"'{self._raw}' DIMENSION '{s_dimension}'")

    def _parse_dimension_param(self: OWNMessage) -> None:
        s_dimension_param: str | None = self._group('dimension_param')
        if s_dimension_param is not None:
            l_dimension_param: list[str] = s_dimension_param.split('#')
            self._dimension_param = l_dimension_param[1:]
            return
        raise ValueError(f"'{self._raw}' DIMENSION_PARAM '{s_dimension_param}'")

    def _parse_dimension_value(self: OWNMessage) -> None:
        s_dimension_value: str | None = self._group('dimension_value')
        if s_dimension_value is not None:
            l_dimension_value: list[str] = s_dimension_value.split('*')
            self._dimension_value = l_dimension_value[1:]
            return
        raise ValueError(f"'{self._raw}' DIMENSION_VALUE '{s_dimension_value}'")

    #==============================================================================================
    #
    #
    #
    #==============================================================================================

    def func_status(self: OWNMessage) -> bool:
        try:
            self._parse_who()
            self._parse_what()
            self._parse_what_param()
            self._parse_where()
            self._parse_where_param()
        except ValueError as e:
            LOGGER.warning(self._group_dict)
            LOGGER.exception(e)
            return False

        self._message_type = "STATUS"
        if self._what == 1000:
            self._family = "COMMAND_TRANSLATION"
        else:
            self._family = "EVENT"

        self._is_valid_message = True
        return True

    def func_status_request(self: OWNMessage) -> bool:
        try:
            self._parse_who()
            self._parse_where()
            self._parse_where_param()
        except ValueError as e:
            LOGGER.warning(self._group_dict)
            LOGGER.exception(e)
            return False
        
        self._family = "REQUEST"
        self._message_type = "STATUS_REQUEST"

        self._is_valid_message = True
        return True

    def func_dimension_writing(self: OWNMessage) -> bool:
        try:
            self._parse_who()
            self._parse_where()
            self._parse_where_param()
            self._parse_dimension()
            self._parse_dimension_param()
            self._parse_dimension_value()
        except ValueError as e:
            LOGGER.warning(self._group_dict)
            LOGGER.exception(e)
            return False

        self._family = "COMMAND"
        self._message_type = "DIMENSION_WRITING"

        self._is_valid_message = True
        return True

    def func_dimension_request(self: OWNMessage) -> bool:
        try:
            self._parse_who()
            self._parse_where()
            self._parse_where_param()
            self._parse_dimension()
        except ValueError as e:
            LOGGER.warning(self._group_dict)
            LOGGER.exception(e)
            return False

        self._family = "REQUEST"
        self._message_type = "DIMENSION_REQUEST"

        self._is_valid_message = True
        return True

    def func_dimension_request_reply(self: OWNMessage) -> bool:
        try:
            self._parse_who()
            self._parse_where()
            self._parse_where_param()
            self._parse_dimension()
            self._parse_dimension_param()
            self._parse_dimension_value()
        except ValueError as e:
            LOGGER.warning(self._group_dict)
            LOGGER.exception(e)
            return False

        self._family = "EVENT"
        self._message_type = "DIMENSION_REQUEST_REPLY"

        self._is_valid_message = True
        return True

    _MESSAGE_TYPES: list[tuple[Pattern[str], Callable[[OWNMessage], bool]]] = [
        ( MSG_RE_STATUS,                  func_status,                  ), 
        ( MSG_RE_STATUS_REQUEST,          func_status_request,          ),
        ( MSG_RE_DIMENSION_WRITING,       func_dimension_writing,       ),
        ( MSG_RE_DIMENSION_REQUEST,       func_dimension_request,       ),
        ( MSG_RE_DIMENSION_REQUEST_REPLY, func_dimension_request_reply, ),
    ]

    #==============================================================================================
    #
    #
    #
    #==============================================================================================

    def __init__(self: OWNMessage, 
                 data: str, 
                 match: Match[str] | None = None,
                 legacy_behavior: bool = True) -> None:
        
        self._raw = data
        self._match = match
        self._group_dict = None

        self._human_readable_log = self._raw
        
        self._who = None
        self._what = None
        self._what_param = None
        self._where = None
        self._where_param = None
        self._dimension = None
        self._dimension_param = None
        self._dimension_value = None

        self._family = ""
        self._is_valid_message = False

        for _re, _func in OWNMessage._MESSAGE_TYPES:
            _m: Match[str] | None = _re.match(self._raw)
            if _m is not None and _func is not None:
                self._match = _m
                _: bool = _func(self)
                break

        if not legacy_behavior:    
            if not self._is_valid_message:
                raise InvalidMessageError(self._raw)

    @property
    def is_event(self: OWNMessage) -> bool:
        return self._family == "EVENT"

    @property
    def is_command(self: OWNMessage) -> bool:
        return self._family == "COMMAND"

    @property
    def is_request(self: OWNMessage) -> bool:
        return self._family == "REQUEST"

    @property
    def is_translation(self: OWNMessage) -> bool:
        return self._family == "COMMAND_TRANSLATION"

    @property
    def is_valid(self: OWNMessage) -> bool:
        return self._is_valid_message

    @property
    def who(self: OWNMessage) -> int:
        """The 'who' ID of the subject of this message"""
        if self._who:
            return self._who
        raise ValueError(f"WHO should not be None - {self._raw} - {self._group_dict}")

    @property
    def where(self: OWNMessage) -> str:
        """The 'where' ID of the subject of this message"""
        if self._where:
            return self._where  # [1:] if self._where.startswith('#') else self._where
        raise ValueError(f"WHERE should not be None - {self._raw} - {self._group_dict}")

    @property
    def interface(self: OWNMessage) -> str | None:
        """The 'where' parameter corresponding to the bus interface of the subject of this message"""
        if ( (self._who in [1, 2, 15]) and
             isinstance(self._where_param, list) and
             (len(self._where_param) > 1) and
             (self._where_param[0] == "4") ):
            return self._where_param[1]
        return None

    @property
    def dimension(self: OWNMessage) -> int:
        """The 'where' ID of the subject of this message"""
        if self._dimension:
            return self._dimension
        raise ValueError(f"DIMENSION should not be None - {self._raw} - {self._group_dict}")

    @property
    def entity(self: OWNMessage) -> str:
        """The ID of the subject of this message"""
        return self.unique_id

    @property
    def unique_id(self: OWNMessage) -> str:
        """The ID of the subject of this message"""
        if self.interface is not None:
            return f"{self.who}-{self.where}#4#{self.interface}"
        else:
            return f"{self.who}-{self.where}"

    @property
    def event_content(self: OWNMessage) -> dict[str, int | str | list[str]]:
        
        if self._who is None:
            raise RuntimeError(f"WHO is None - {self._raw} - {self._group_dict}")
        
        _event: dict[str, int | str | list[str]] = {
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
    def human_readable_log(self: OWNMessage) -> str:
        """A human readable log of the event"""
        return self._human_readable_log

    @property
    def _interface_log_text(self: OWNMessage) -> str:
        return f" on interface {self.interface}" if self.interface is not None else ""

    @property
    def is_general(self: OWNMessage) -> bool:
        return (self._who in [1, 2]) and (self._where == '0')
        # if self.who == 1 or self.who == 2:
        #     if self._where == "0":
        #         return True
        # else:
        #     return False

    @property
    def is_group(self) -> bool:
        return (self._who in [1, 2]) and (self._where is not None) and (self._where.startswith('#'))
        # if self.who == 1 or self.who == 2:
        #     if self._where.startswith("#"):
        #         return True
        #     else:
        #         return False
        # else:
        #     return False

    @property
    def is_area(self) -> bool:
        return (self._who in [1, 2]) and (self._where is not None) and self._where in self.WHERE_AREAS

        # if self.who == 1 or self.who == 2:
        #     try:
        #         if (
        #             self._where == "00"
        #             or self._where == "100"
        #             or (
        #                 len(self._where) == 1
        #                 and int(self._where) > 0
        #                 and int(self._where) < 10
        #             )
        #         ):
        #             return True
        #         else:
        #             return False
        #     except ValueError:
        #         return False
        # else:
        #     return False

    @property
    def group(self) -> int:
        if self.is_group and (self._where is not None):
            return int(self._where[1:])
        raise ValueError(f"WHERE is not a group {self._where} - use is_group to check first")

    @property
    def area(self) -> int:
        if self.is_area and (self._where is not None):
            return self.WHERE_AREAS.index(self._where)
        raise ValueError(f"WHERE is not an area {self._where} - use is_area to check first")

    def __repr__(self) -> str:
        return self._raw

    def __str__(self) -> str:
        return self._raw

    #==============================================================================================
    #
    #
    #
    #==============================================================================================

    @staticmethod
    def parse(data: str) -> OWNMessage | None:
        from .own_message_factory import message_factory
        return message_factory(data)
    