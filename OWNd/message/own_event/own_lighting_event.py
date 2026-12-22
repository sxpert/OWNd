import datetime

from .own_event import OWNEvent

from re import Match

MESSAGE_TYPE_MOTION = "motion_detected"
MESSAGE_TYPE_PIR_SENSITIVITY = "pir_sensitivity"
MESSAGE_TYPE_ILLUMINANCE = "illuminance_value"
MESSAGE_TYPE_MOTION_TIMEOUT = "motion_timeout"

PIR_SENSITIVITY_MAPPING = ["low", "medium", "high", "very high"]


class OWNLightingEvent(OWNEvent):
    WHO = 1

    def __init__(self, data: str, match: Match[str] | None = None) -> None:
        super().__init__(data, match)

        self._type = None
        self._state = None
        self._brightness = None
        self._brightness_preset = None
        self._transition = None
        self._timer = None
        self._blinker = None
        self._illuminance = None
        self._motion = False
        self._pir_sensitivity = None
        self._motion_timeout = None

        if self._what is not None and self._what != 1000:
            self._state = self._what

            if self._state == 0:  # Light off
                self._human_readable_log = (
                    f"Light {self._where}{self._interface_log_text} is switched off."
                )
            elif self._state == 1:  # Light on
                self._human_readable_log = (
                    f"Light {self._where}{self._interface_log_text} is switched on."
                )
            elif self._state > 1 and self._state < 11:  # Light dimmed to preset value
                self._brightness_preset = self._state
                # self._brightness = self._state * 10
                self._human_readable_log = f"Light {self._where}{self._interface_log_text} is switched on at brightness level {self._state}."  # pylint: disable=line-too-long
            elif self._state == 11:  # Timer at 1m
                self._timer = 60
                self._human_readable_log = f"Light {self._where}{self._interface_log_text} is switched on for {self._timer}s."
            elif self._state == 12:  # Timer at 2m
                self._timer = 120
                self._human_readable_log = f"Light {self._where}{self._interface_log_text} is switched on for {self._timer}s."
            elif self._state == 13:  # Timer at 3m
                self._timer = 180
                self._human_readable_log = f"Light {self._where}{self._interface_log_text} is switched on for {self._timer}s."
            elif self._state == 14:  # Timer at 4m
                self._timer = 240
                self._human_readable_log = f"Light {self._where}{self._interface_log_text} is switched on for {self._timer}s."
            elif self._state == 15:  # Timer at 5m
                self._timer = 300
                self._human_readable_log = f"Light {self._where}{self._interface_log_text} is switched on for {self._timer}s."
            elif self._state == 16:  # Timer at 15m
                self._timer = 900
                self._human_readable_log = f"Light {self._where}{self._interface_log_text} is switched on for {self._timer}s."
            elif self._state == 17:  # Timer at 30s
                self._timer = 30
                self._human_readable_log = f"Light {self._where}{self._interface_log_text} is switched on for {self._timer}s."
            elif self._state == 18:  # Timer at 0.5s
                self._timer = 0.5
                self._human_readable_log = f"Light {self._where}{self._interface_log_text} is switched on for {self._timer}s."
            elif self._state >= 20 and self._state <= 29:  # Light blinking
                self._blinker = 0.5 * (self._state - 19)
                self._human_readable_log = f"Light {self._where}{self._interface_log_text} is blinking every {self._blinker}s."
            elif self._state == 34:  # Motion detected
                self._type = MESSAGE_TYPE_MOTION
                self._motion = True
                self._human_readable_log = f"Light/motion sensor {self._where}{self._interface_log_text} detected motion"

        if self._dimension is not None:
            if self._dimension == 1 or self._dimension == 4:  # Brightness value
                self._brightness = int(self._dimension_value[0]) - 100
                self._transition = int(self._dimension_value[1])
                if self._brightness == 0:
                    self._state = 0
                    self._human_readable_log = f"Light {self._where}{self._interface_log_text} is switched off."
                else:
                    self._state = 1
                    self._human_readable_log = f"Light {self._where}{self._interface_log_text} is switched on at {self._brightness}%."
            elif self._dimension == 2:  # Time value
                self._timer = (
                    int(self._dimension_value[0]) * 3600
                    + int(self._dimension_value[1]) * 60
                    + int(self._dimension_value[2])
                )
                self._human_readable_log = f"Light {self._where}{self._interface_log_text} is switched on for {self._timer}s."
            elif self._dimension == 5:  # PIR sensitivity
                self._type = MESSAGE_TYPE_PIR_SENSITIVITY
                self._pir_sensitivity = int(self._dimension_value[0])
                self._human_readable_log = f"Light/motion sensor {self._where}{self._interface_log_text} PIR sesitivity is {PIR_SENSITIVITY_MAPPING[self._pir_sensitivity]}."  # pylint: disable=line-too-long
            elif self._dimension == 6:  # Illuminance value
                self._type = MESSAGE_TYPE_ILLUMINANCE
                self._illuminance = int(self._dimension_value[0])
                self._human_readable_log = f"Light/motion sensor {self._where}{self._interface_log_text} detected an illuminance value of {self._illuminance} lx."  # pylint: disable=line-too-long
            elif self._dimension == 7:  # Motion timeout value
                self._type = MESSAGE_TYPE_MOTION_TIMEOUT
                self._motion_timeout = datetime.timedelta(
                    hours=int(self._dimension_value[0]),
                    minutes=int(self._dimension_value[1]),
                    seconds=int(self._dimension_value[2]),
                )
                self._human_readable_log = f"Light/motion sensor {self._where}{self._interface_log_text} has timeout set to {self._motion_timeout}."  # pylint: disable=line-too-long
            elif self._dimension_value is not None:
                self._human_readable_log = f"Light/motion sensor {self._where}{self._interface_log_text} has sent an unknown dimension {self._dimension}."
            else:
                pass

    @property
    def message_type(self):
        return self._type

    @property
    def brightness_preset(self):
        return self._brightness_preset

    @property
    def brightness(self):
        return self._brightness

    @property
    def transition(self):
        return self._transition

    @property
    def is_on(self) -> bool:
        return 0 < self._state < 32

    @property
    def timer(self):
        return self._timer

    @property
    def blinker(self):
        return self._blinker

    @property
    def illuminance(self):
        return self._illuminance

    @property
    def motion(self) -> bool:
        return self._motion

    @property
    def pir_sensitivity(self):
        return self._pir_sensitivity

    @property
    def motion_timeout(self) -> datetime.timedelta:
        return self._motion_timeout
