from __future__ import annotations

import datetime
from logging import Logger, getLogger

logger: Logger = getLogger(__name__)

from .own_event import OWNEvent

from re import Match

class OWNGatewayEvent(OWNEvent):
    WHO = 13

    def __init__(self: OWNGatewayEvent, data: str, match: Match[str] | None = None) -> None:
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

        self._ip_address = None
        self._netmask = None
        self._mac_address = None

        self._device_type = None
        self._firmware_version = None

        self._uptime = None

        self._kernel_version = None
        self._distribution_version = None

        logger.debug(f"{self.__class__.__name__} {self._raw}")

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
            self._human_readable_log = f"Gateway's internal time is: {self._hour}:{self._minute}:{self._second} UTC {self._timezone}."  # pylint: disable=line-too-long

        elif self._dimension == 1:
            self._year = self._dimension_value[3]
            self._month = self._dimension_value[2]
            self._day = self._dimension_value[1]
            self._date = datetime.date(
                year=int(self._year), month=int(self._month), day=int(self._day)
            )
            self._human_readable_log = (
                f"Gateway's internal date is: {self._year}-{self._month}-{self._day}."
            )

        elif self._dimension == 10:
            self._ip_address = f"{self._dimension_value[0]}.{self._dimension_value[1]}.{self._dimension_value[2]}.{self._dimension_value[3]}"  # pylint: disable=line-too-long
            self._human_readable_log = f"Gateway's IP address is: {self._ip_address}."

        elif self._dimension == 11:
            self._netmask = f"{self._dimension_value[0]}.{self._dimension_value[1]}.{self._dimension_value[2]}.{self._dimension_value[3]}"  # pylint: disable=line-too-long
            self._human_readable_log = f"Gateway's netmask is: {self._netmask}."

        elif self._dimension == 12:
            self._mac_address = f"{int(self._dimension_value[0]):02x}:{int(self._dimension_value[1]):02x}:{int(self._dimension_value[2]):02x}:{int(self._dimension_value[3]):02x}:{int(self._dimension_value[4]):02x}:{int(self._dimension_value[5]):02x}"  # pylint: disable=line-too-long
            self._human_readable_log = f"Gateway's MAC address is: {self._mac_address}."

        elif self._dimension == 15:
            if self._dimension_value[0] == "2":
                self._device_type = "MHServer"
            elif self._dimension_value[0] == "4":
                self._device_type = "MH200"
            elif self._dimension_value[0] == "6":
                self._device_type = "F452"
            elif self._dimension_value[0] == "7":
                self._device_type = "F452V"
            elif self._dimension_value[0] == "11":
                self._device_type = "MHServer2"
            elif self._dimension_value[0] == "13":
                self._device_type = "H4684"
            elif self._dimension_value[0] == "200":
                self._device_type = "F454"
            else:
                self._device_type = f"Unknown ({self._dimension_value[0]})"
            self._human_readable_log = f"Gateway device type is: {self._device_type}."

        elif self._dimension == 16:
            self._firmware_version = f"{self._dimension_value[0]}.{self._dimension_value[1]}.{self._dimension_value[2]}"  # pylint: disable=line-too-long
            self._human_readable_log = (
                f"Gateway's firmware version is: {self._firmware_version}."
            )

        elif self._dimension == 19:
            self._uptime = datetime.timedelta(
                days=int(self._dimension_value[0]),
                hours=int(self._dimension_value[1]),
                minutes=int(self._dimension_value[2]),
                seconds=int(self._dimension_value[3]),
            )
            self._human_readable_log = f"Gateway's uptime is: {self._uptime}."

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
                f"{self._year}-{self._month}-{self._day}T{self._hour}:{self._minute}:{self._second}{self._timezone}"  # pylint: disable=line-too-long
            )
            self._human_readable_log = (
                f"Gateway's internal datetime is: {self._datetime}."
            )

        elif self._dimension == 23:
            self._kernel_version = f"{self._dimension_value[0]}.{self._dimension_value[1]}.{self._dimension_value[2]}"  # pylint: disable=line-too-long
            self._human_readable_log = (
                f"Gateway's kernel version is: {self._kernel_version}."
            )

        elif self._dimension == 24:
            self._distribution_version = f"{self._dimension_value[0]}.{self._dimension_value[1]}.{self._dimension_value[2]}"  # pylint: disable=line-too-long
            self._human_readable_log = (
                f"Gateway's distribution version is: {self._distribution_version}."
            )

    @property
    def time(self) -> str | None:
        """Gateway's internal time (dimension 0)."""
        if self._hour is None:
            return None
        return f"{self._hour}:{self._minute}:{self._second}"

    @property
    def timezone(self) -> str | None:
        """Gateway's internal timezone (dimension 0)."""
        return self._timezone

    @property
    def date(self) -> datetime.date | None:
        """Gateway's internal date (dimension 1)."""
        return self._date

    @property
    def datetime(self) -> datetime.datetime | None:
        """Gateway's internal datetime (dimension 22)."""
        return self._datetime

    @property
    def ip_address(self) -> str | None:
        """Gateway's IP address (dimension 10)."""
        return self._ip_address

    @property
    def netmask(self) -> str | None:
        """Gateway's netmask (dimension 11)."""
        return self._netmask

    @property
    def mac_address(self) -> str | None:
        """Gateway's MAC address (dimension 12)."""
        return self._mac_address

    @property
    def device_type(self) -> str | None:
        """Gateway's device type (dimension 15)."""
        return self._device_type

    @property
    def firmware_version(self) -> str | None:
        """Gateway's firmware version (dimension 16)."""
        return self._firmware_version

    @property
    def uptime(self) -> datetime.timedelta | None:
        """Gateway's uptime (dimension 19)."""
        return self._uptime

    @property
    def kernel_version(self) -> str | None:
        """Gateway's kernel version (dimension 23)."""
        return self._kernel_version

    @property
    def distribution_version(self) -> str | None:
        """Gateway's distribution version (dimension 24)."""
        return self._distribution_version
