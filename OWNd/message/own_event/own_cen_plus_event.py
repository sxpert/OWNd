from __future__ import annotations

from logging import Logger, getLogger
logger: Logger = getLogger(__name__)

from .own_event import OWNEvent

from re import Match

class OWNCENPlusEvent(OWNEvent):
    WHO = 25

    STATE_SHORT_PRESSED = 21
    STATE_HELD          = 22
    STATE_STILL_HELD    = 23
    STATE_RELEASED      = 24
    STATE_SLOW_CW       = 25
    STATE_FAST_CW       = 26
    STATE_SLOW_CCW      = 27
    STATE_FAST_CCW      = 28

    STATES: dict[int, str] = {
        STATE_SHORT_PRESSED: "has been pressed",
        STATE_HELD         : "is being held pressed",
        STATE_STILL_HELD   : "is still being held pressed",
        STATE_RELEASED     : "has been released",
        STATE_SLOW_CW      : "has been slowly rotated clockwise",
        STATE_FAST_CW      : "has been quickly rotated clockwise",
        STATE_SLOW_CCW     : "has been slowly rotated counter-clockwise",
        STATE_FAST_CCW     : "has been quickly rotated counter-clockwise",
    }

    _state: int
    _object: int   # should be 'scenario'
    push_button: int 

    def __init__(self: OWNCENPlusEvent, data: str, match: Match[str] | None = None) -> None:
        super().__init__(data)

        if self._what is None:
            raise ValueError(f"WHAT is None")
        if type(self._what) is str:
            if not self._what.isnumeric():
                raise ValueError(f"WHAT {self._what} is not a number - unable to set _state")
            self._state = int(self._what)
        elif type(self._what) is int: 
            self._state = self._what
        else:
            raise ValueError(f"Unable to set _state with WHAT {self._what}")
        
        if self._where is None:
            raise ValueError(f"WHERE is None")
        if type(self._where) is str:
            if  not self._where.isnumeric():
                raise ValueError(f"WHERE {self._where} is not a number - unable to set _object")
            self._object = int(self._where[1:])
        else:
            raise ValueError(f"WHERE as number is not implemented {self._where}")
        
        if self._what_param is None:
            raise ValueError(f"WHAT_PARAM is None")
        if not (type(self._what_param) is list and len(self._what_param) > 0):
            raise ValueError(f"WHAT_PARAM {self._what_param} is not the expected list of numbers - unable to set push_button")
        _wp = self._what_param[0]
        if not (type(_wp) is str and _wp.isnumeric()):
            raise ValueError(f"WHAT_PARAM {_wp} is the wrong type - unable to set push_button")
        self.push_button = int(_wp)
        
        if self._state in self.STATES.keys():
            self._human_readable_log = f"Button {self.push_button} of CEN+ object {self._object} {self.STATES[self._state]}"
        else:
            logger.debug(f"Unable to decode state: unknown value {self._state}")

    @property
    def is_short_pressed(self: OWNCENPlusEvent) -> bool:
        return self._state == 21

    @property
    def is_held(self: OWNCENPlusEvent) -> bool:
        return self._state == 22

    @property
    def is_still_held(self: OWNCENPlusEvent) -> bool:
        return self._state == 23

    @property
    def is_released(self: OWNCENPlusEvent) -> bool:
        return self._state == 24

    @property
    def is_slowly_turned_cw(self: OWNCENPlusEvent) -> bool:
        return self._state == 25

    @property
    def is_quickly_turned_cw(self: OWNCENPlusEvent) -> bool:
        return self._state == 26

    @property
    def is_slowly_turned_ccw(self: OWNCENPlusEvent) -> bool:
        return self._state == 27

    @property
    def is_quickly_turned_ccw(self: OWNCENPlusEvent) -> bool:
        return self._state == 28

    @property
    def human_readable_log(self: OWNCENPlusEvent) -> str:
        return self._human_readable_log
