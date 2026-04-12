from __future__ import annotations

from logging import Logger, getLogger
logger: Logger = getLogger(__name__)

from .own_event import OWNEvent

from re import Match

class OWNDryContactEvent(OWNEvent):
    WHO = 25

    REPORTED  = 0
    DETECTION = 1

    STATE_OFF = 0
    STATE_ON  = 1

    ALERT_TYPES: dict[int, str] = {
        REPORTED:  "reported",
        DETECTION: "detected",
    }

    STATES: dict[int, str] = {
        STATE_OFF: "OFF",
        STATE_ON:  "ON",
    }

    _state: int
    _detection: int
    _sensor: str

    def __init__(self: OWNDryContactEvent, data: str, match: Match[str] | None = None) -> None:
        super().__init__(data)

        self._state = 1 if self._what == 31 else 0
        self._detection = int(self._what_param[0]) # pyright: ignore[reportOptionalSubscript, reportUnknownArgumentType]
        self._sensor = self._where[1:] # pyright: ignore[reportUnknownMemberType, reportOptionalSubscript]

        self._human_readable_log = f"Sensor {self._sensor} {self.ALERT_TYPES[self._detection]} {self.STATES[self._state]}." # pyright: ignore[reportUnknownMemberType]

        # if self._detection == 1:
        #     self._human_readable_log = (
        #         f"Sensor {self._sensor} detected {'ON' if self._state == 1 else 'OFF'}."
        #     )
        # else:
        #     self._human_readable_log = (
        #         f"Sensor {self._sensor} reported {'ON' if self._state == 1 else 'OFF'}."
        #     )

    @property
    def is_on(self: OWNDryContactEvent) -> bool:
        return self._state == 1

    @property
    def is_detection(self: OWNDryContactEvent) -> bool:
        return self._detection == 1

    @property
    def human_readable_log(self: OWNDryContactEvent) -> str:
        return self._human_readable_log
