from __future__ import annotations
from __future__ import annotations

from logging import Logger, getLogger
logger: Logger = getLogger(__name__)

import datetime
from re import Match

from .own_command import OWNCommand


class OWNGatewayCommand(OWNCommand):
    WHO = 13

    def __init__(self: OWNGatewayCommand, data: str, match: Match[str] | None = None) -> None:
        super().__init__(data, match)

        self._year = None
        self._month = None
        self._day = None
        self._hour = None
        self._minute = None
        self._second = None
        self._timezone = None

        self._time = None
        self._date = None
        self._datetime = None

        if self._dimension == 0:
            self._hour = self._dimension_value[0]
            self._minute = self._dimension_value[1]
            self._second = self._dimension_value[2]
            # Timezone is sometimes missing from messages, assuming UTC
            if self._dimension_value[3] != "":
                self._timezone = (
                    f"+{self._dimension_value[3][1:]}:00"
                    if self._dimension_value[3][0] == "0"
                    else f"-{self._dimension_value[3][1:]}:00"
                )
            else:
                self._timezone = ""
            self._time = datetime.time.fromisoformat(
                f"{self._hour}:{self._minute}:{self._second}{self._timezone}"
            )
            self._human_readable_log = (
                f"Gateway broadcasting internal time: {self._time}."
            )

        elif self._dimension == 1:
            self._year = self._dimension_value[3]
            self._month = self._dimension_value[2]
            self._day = self._dimension_value[1]
            self._date = datetime.date(
                year=int(self._year), month=int(self._month), day=int(self._day)
            )
            self._human_readable_log = (
                f"Gateway broadcasting internal date: {self._date}."
            )

        elif self._dimension == 22:
            self._hour = self._dimension_value[0]
            self._minute = self._dimension_value[1]
            self._second = self._dimension_value[2]
            # Timezone is sometimes missing from messages, assuming UTC
            if self._dimension_value[3] != "":
                self._timezone = (
                    f"+{self._dimension_value[3][1:]}:00"
                    if self._dimension_value[3][0] == "0"
                    else f"-{self._dimension_value[3][1:]}:00"
                )
            else:
                self._timezone = ""
            self._day = self._dimension_value[5]
            self._month = self._dimension_value[6]
            self._year = self._dimension_value[7]
            self._datetime = datetime.datetime.fromisoformat(
                f"{self._year}-{self._month}-{self._day}*{self._hour}:{self._minute}:{self._second}{self._timezone}"  # pylint: disable=line-too-long
            )
            self._human_readable_log = (
                f"Gateway broadcasting internal datetime: {self._datetime}."
            )

    @classmethod
    def get_timezone_info(cls, time_zone: str) -> tzinfo:
        """obtain timezone info"""
        timezone = pytz.timezone(time_zone)
        return timezone

    @classmethod
    def _get_timezone(cls, time_zone: str | tzinfo) -> tzinfo:
        if type(time_zone) is str:
            return cls.get_timezone_info(time_zone)
        return time_zone

    @classmethod
    def set_datetime_to_now(cls, time_zone: str | tzinfo):
        """this call is blocking
        use hass.async_add_executor_job"""
        timezone = cls._get_timezone(time_zone)
        now = timezone.localize(datetime.datetime.now())
        timezone_offset = (
            f"0{now.strftime('%z')[1:3]}"
            if now.strftime("%z")[0] == "+"
            else f"1{now.strftime('%z')[1:3]}"
        )
        message = cls(
            f"*#13**#22*{now.strftime('%H*%M*%S')}*{timezone_offset}*0{now.strftime('%w*%d*%m*%Y##')}"  # pylint: disable=line-too-long
        )
        message._human_readable_log = f"Setting gateway time to: {message._datetime}."
        return message

    @classmethod
    def set_date_to_today(cls, time_zone: str | tzinfo):
        timezone = cls._get_timezone(time_zone)
        now = timezone.localize(datetime.datetime.now())
        message = cls(f"*#13**#1*0{now.strftime('%w*%d*%m*%Y##')}")
        message._human_readable_log = f"Setting gateway date to: {message._date}."
        return message

    @classmethod
    def set_time_to_now(cls, time_zone: str | tzinfo):
        timezone = cls._get_timezone(time_zone)
        now = timezone.localize(datetime.datetime.now())
        timezone_offset = (
            f"0{now.strftime('%z')[1:3]}"
            if now.strftime("%z")[0] == "+"
            else f"1{now.strftime('%z')[1:3]}"
        )
        message = cls(f"*#13**#0*{now.strftime('%H*%M*%S')}*{timezone_offset}*##")
        message._human_readable_log = f"Setting gateway time to: {message._time}."
        return message

