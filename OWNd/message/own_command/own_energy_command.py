import datetime
from dateutil.relativedelta import relativedelta

from .own_command import OWNCommand

from ..common.energy import *

class OWNEnergyCommand(OWNCommand):
    WHO = 18

    @classmethod
    def start_sending_instant_power(cls, where: int, duration: int = 65):
        _where = f"{where}#0" if str(where).startswith("7") else str(where)
        duration = 255 if duration > 255 else duration
        message = cls(f"*#18*{_where}*#1200#1*{duration}##")
        message._human_readable_log = f"Requesting instant power draw update from sensor {_where} for {duration} minutes."  # pylint: disable=line-too-long
        return message

    @classmethod
    def get_hourly_consumption(cls, where: int, date: datetime.date):
        _where = f"{where}#0" if str(where).startswith("7") else str(where)
        today = datetime.date.today()
        one_year_ago = datetime.date(
            year=today.year - 1, month=today.month, day=today.day
        )
        if date < one_year_ago:
            return None
        message = cls(f"*#18*{_where}*511#{date.month}#{date.day}##")
        message._human_readable_log = (
            f"Requesting hourly power consumption from sensor {_where} for {date}."
        )
        return message

    @classmethod
    def get_partial_daily_consumption(cls, where: int):
        _where = f"{where}#0" if str(where).startswith("7") else str(where)
        message = cls(f"*#18*{_where}*54##")
        message._human_readable_log = (
            f"Requesting today's partial power consumption from sensor {_where}."
        )
        return message

    @classmethod
    def get_daily_consumption(cls, where: int, year: int, month: int):
        _where = f"{where}#0" if str(where).startswith("7") else str(where)
        today = datetime.date.today()
        one_year_ago = today - relativedelta(years=1)
        two_year_ago = today - relativedelta(years=2)
        target = datetime.date(year=year, month=month, day=1)
        if target > today:
            return None
        elif target > one_year_ago:
            message = cls(f"*18*59#{month}*{_where}##")
        elif target > two_year_ago:
            message = cls(f"*18*510#{month}*{_where}##")
        else:
            return None
        message._human_readable_log = f"Requesting daily power consumption for {year}-{month} from sensor {_where}."  # pylint: disable=line-too-long
        return message

    @classmethod
    def get_partial_monthly_consumption(cls, where: int):
        _where = f"{where}#0" if str(where).startswith("7") else str(where)
        message = cls(f"*#18*{_where}*53##")
        message._human_readable_log = (
            f"Requesting this month's partial power consumption from sensor {_where}."
        )
        return message

    @classmethod
    def get_monthly_consumption(cls, where: int, year: int, month: int):
        _where = f"{where}#0" if str(where).startswith("7") else str(where)
        message = cls(f"*#18*{_where}*52#{str(year)[2:]}#{month}##")
        message._human_readable_log = f"Requesting monthly power consumption for {year}-{month} from sensor {_where}."  # pylint: disable=line-too-long
        return message

    @classmethod
    def get_total_consumption(cls, where: int):
        _where = f"{where}#0" if str(where).startswith("7") else str(where)
        message = cls(f"*#18*{_where}*51##")
        message._human_readable_log = (
            f"Requesting total power consumption from sensor {_where}."
        )
        return message
