from __future__ import annotations

import datetime

from logging import Logger, getLogger
logger: Logger = getLogger(__name__)
from typing import Any

from .own_event import OWNEvent

from re import Match

MESSAGE_TYPE_ACTIVE_POWER = "active_power"
MESSAGE_TYPE_ENERGY_TOTALIZER = "energy_totalizer"
MESSAGE_TYPE_HOURLY_CONSUMPTION = "hourly_consumption"
MESSAGE_TYPE_DAILY_CONSUMPTION = "daily_consumption"
MESSAGE_TYPE_MONTHLY_CONSUMPTION = "monthly_consumption"
MESSAGE_TYPE_CURRENT_DAY_CONSUMPTION = "current_day_partial_consumption"
MESSAGE_TYPE_CURRENT_MONTH_CONSUMPTION = "current_month_partial_consumption"
MESSAGE_TYPE_UPDATE_SUBSCRIPTION = "update_subscription"

class OWNEnergyEvent(OWNEvent):
    WHO = 18



    def __init__(self: OWNEnergyEvent, data: str, match: Match[str] | None = None) -> None:
        super().__init__(data, match)

        if self._where is None:
            raise TypeError('self._where is None')
        if not isinstance(self._dimension_param, list):
            raise TypeError(f"self._dimension_param '{self._dimension_param}' is not a list ")
        if not isinstance(self._dimension_value, list):
            raise TypeError(f"self._dimension_value '{self._dimension_value}' is not a list ")

        if not self._where.startswith("5") and not self._where.startswith("7"):
            return None

        self._type = None
        self._sensor = self._where[1:]
        self._active_power = 0
        self._total_consumption = 0
        self._hourly_consumption: dict[str, Any] = dict()
        self._daily_consumption: dict[str, Any] = dict()
        self._current_day_partial_consumption = 0
        self._monthly_consumption: dict[str, Any] = dict()
        self._current_month_partial_consumption = 0
        self._update_subscription: dict[str, Any] = dict()

        if self._dimension is not None:
            if self._dimension == 113:
                self._type = MESSAGE_TYPE_ACTIVE_POWER
                self._active_power = int(self._dimension_value[0])
                self._human_readable_log = f"Sensor {self._sensor} is reporting an active power draw of {self._active_power} W."  # pylint: disable=line-too-long
            elif self._dimension == 511:
                _now = datetime.date.today()
                _raw_message_date = datetime.date(
                    _now.year,
                    int(self._dimension_param[0]),
                    int(self._dimension_param[1]),
                )
                try:
                    if _raw_message_date > _now:
                        _message_date = datetime.date(
                            _now.year - 1,
                            int(self._dimension_param[0]),
                            int(self._dimension_param[1]),
                        )
                    else:
                        _message_date = datetime.date(
                            _now.year,
                            int(self._dimension_param[0]),
                            int(self._dimension_param[1]),
                        )
                except ValueError:
                    return None
                if int(self._dimension_value[0]) != 25:
                    self._type = MESSAGE_TYPE_HOURLY_CONSUMPTION
                    self._hourly_consumption["date"] = _message_date
                    self._hourly_consumption["hour"] = int(self._dimension_value[0]) - 1
                    self._hourly_consumption["value"] = int(self._dimension_value[1])
                    self._human_readable_log = f"Sensor {self._sensor} is reporting a power consumption of {self._hourly_consumption['value']} Wh for {self._hourly_consumption['date']} at {self._hourly_consumption['hour']}."  # pylint: disable=line-too-long
                else:
                    self._type = MESSAGE_TYPE_DAILY_CONSUMPTION
                    self._daily_consumption["date"] = _message_date
                    self._daily_consumption["value"] = int(self._dimension_value[1])
                    self._human_readable_log = f"Sensor {self._sensor} is reporting a power consumption of {self._daily_consumption['value']} Wh for {self._daily_consumption['date']}."  # pylint: disable=line-too-long
            elif self._dimension == 513 or self._dimension == 514:

                _now = datetime.date.today()
                _raw_message_date = datetime.date(
                    _now.year, int(self._dimension_param[0]), 1
                )
                try:
                    if self._dimension == 513 and _raw_message_date > _now:
                        _message_date = datetime.date(
                            _now.year - 1,
                            int(self._dimension_param[0]),
                            int(self._dimension_value[0]),
                        )
                    elif self._dimension == 514:
                        if _raw_message_date > _now:
                            _message_date = datetime.date(
                                _now.year - 2,
                                int(self._dimension_param[0]),
                                int(self._dimension_value[0]),
                            )
                        else:
                            _message_date = datetime.date(
                                _now.year - 1,
                                int(self._dimension_param[0]),
                                int(self._dimension_value[0]),
                            )
                    else:
                        _message_date = datetime.date(
                            _now.year,
                            int(self._dimension_param[0]),
                            int(self._dimension_value[0]),
                        )
                except ValueError:
                    return None
                self._type = MESSAGE_TYPE_DAILY_CONSUMPTION
                self._daily_consumption["date"] = _message_date
                self._daily_consumption["value"] = int(self._dimension_value[1])
                self._human_readable_log = f"Sensor {self._sensor} is reporting a power consumption of {self._daily_consumption['value']} Wh for {self._daily_consumption['date']}."  # pylint: disable=line-too-long
            elif self._dimension == 52:
                self._type = MESSAGE_TYPE_MONTHLY_CONSUMPTION

                try:
                    month = int(self._dimension_param[1])
                    if not 1 <= month <= 12:
                        raise ValueError(f"Invalid month: {month}")
                except (ValueError, IndexError) as e:
                    raise ValueError(
                        f"Invalid dimension param: {self._dimension_param!r}"
                    ) from e

                _message_date = datetime.date(
                    int(f"20{self._dimension_param[0]}"), month, 1
                )
                self._monthly_consumption["date"] = _message_date
                self._monthly_consumption["value"] = int(self._dimension_value[0])
                self._human_readable_log = f"Sensor {self._sensor} is reporting a power consumption of {self._monthly_consumption['value']} Wh for {self._monthly_consumption['date'].strftime('%B %Y')}."  # pylint: disable=line-too-long
            elif self._dimension == 51:
                self._type = MESSAGE_TYPE_ENERGY_TOTALIZER
                self._total_consumption = int(self._dimension_value[0])
                self._human_readable_log = f"Sensor {self._sensor} is reporting a total power consumption of {self._total_consumption} Wh."  # pylint: disable=line-too-long
            elif self._dimension == 54:
                self._type = MESSAGE_TYPE_CURRENT_DAY_CONSUMPTION
                self._current_day_partial_consumption = int(self._dimension_value[0])
                self._human_readable_log = f"Sensor {self._sensor} is reporting a power consumption of {self._current_day_partial_consumption} Wh up to now today."  # pylint: disable=line-too-long
            elif self._dimension == 53:
                self._type = MESSAGE_TYPE_CURRENT_MONTH_CONSUMPTION
                self._current_month_partial_consumption = int(self._dimension_value[0])
                self._human_readable_log = f"Sensor {self._sensor} is reporting a power consumption of {self._current_month_partial_consumption} Wh up to now this month."  # pylint: disable=line-too-long
            elif self._dimension == 1200:
                # Server event confirming the automatic update subscription:
                # *#18*<where>*1200#<Type>*<Time>## (WHO_18 doc, p.17).
                # Parser splits on '#': type lands in _dimension_param, the
                # '*'-separated time lands in _dimension_value.
                try:
                    sub_type = int(self._dimension_param[0])
                    interval_minutes = int(self._dimension_value[0])
                except (ValueError, IndexError) as e:
                    raise ValueError(
                        f"Invalid dimension param: {self._dimension_param!r}, "
                        f"{self._dimension_value!r}"
                    ) from e

                _subscribed_types = {1: "active power"}
                type_name = _subscribed_types.get(sub_type, f"type {sub_type}")
                self._type = MESSAGE_TYPE_UPDATE_SUBSCRIPTION
                self._update_subscription["type"] = sub_type
                self._update_subscription["interval_minutes"] = interval_minutes
                self._human_readable_log = f"Sensor {self._sensor} is subscribed to {type_name} updates every {interval_minutes} minutes."  # pylint: disable=line-too-long

    @property
    def message_type(self):
        return self._type

    @property
    def active_power(self):
        return self._active_power

    @property
    def total_consumption(self):
        return self._total_consumption

    @property
    def hourly_consumption(self):
        return self._hourly_consumption

    @property
    def daily_consumption(self):
        return self._daily_consumption

    @property
    def current_day_partial_consumption(self):
        return self._current_day_partial_consumption

    @property
    def monthly_consumption(self):
        return self._monthly_consumption

    @property
    def current_month_partial_consumption(self):
        return self._current_month_partial_consumption

    @property
    def update_subscription(self):
        return self._update_subscription

    @property
    def human_readable_log(self):
        return self._human_readable_log
