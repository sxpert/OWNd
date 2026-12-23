from .own_command import OWNCommand

from ..common.heating import *

class OWNHeatingCommand(OWNCommand):
    WHO = 4

    @classmethod
    def status(cls, where):
        message = cls(f"*#4*{where}##")
        message._human_readable_log = f"Requesting climate status update for {message._where}{message._interface_log_text}."
        return message

    @classmethod
    def get_temperature(cls, where):
        message = cls(f"*#4*{where}*0##")
        message._human_readable_log = f"Requesting climate status update for {message._where}{message._interface_log_text}."
        return message

    @classmethod
    def set_mode(cls, where, mode: str, standalone=False):
        central_local = re.compile(r"^#0#\d+$")
        if central_local.match(str(where)):
            zone = where
            zone_name = f"zone {int(where.split('#')[-1])}"
        else:
            zone = int(where.split("#")[-1]) if where.startswith("#") else int(where)
            zone_name = f"zone {zone}" if zone > 0 else "general"

            if standalone:
                zone = f"#{zone}" if zone == 0 else str(zone)
            else:
                zone = f"#{zone}"

        mode_name = mode
        if mode == CLIMATE_MODE_OFF:
            mode = 303
        elif mode == CLIMATE_MODE_AUTO:
            mode = 311
        else:
            return None

        message = cls(f"*4*{mode}*{zone}##")
        message._human_readable_log = f"Setting {zone_name} mode to '{mode_name}'."
        return message

    @classmethod
    def turn_off(cls, where, standalone=False):
        return cls.set_mode(where=where, mode=CLIMATE_MODE_OFF, standalone=standalone)

    @classmethod
    def set_temperature(cls, where, temperature: float, mode: str, standalone=False):
        central_local = re.compile(r"^#0#\d+$")
        if central_local.match(str(where)):
            zone = where
            zone_name = f"zone {int(where.split('#')[-1])}"
        else:
            zone = int(where.split("#")[-1]) if where.startswith("#") else int(where)
            zone_name = f"zone {zone}" if zone > 0 else "general"

            if standalone:
                zone = f"#{zone}" if zone == 0 else str(zone)
            else:
                zone = f"#{zone}"

        temperature = round(temperature * 2) / 2
        if temperature < 5.0:
            temperature = 5.0
        elif temperature > 40.0:
            temperature = 40.0
        temperature_print = f"{temperature}"
        temperature = int(temperature * 10)

        mode_name = mode
        if mode == CLIMATE_MODE_HEAT:
            mode = 1
        elif mode == CLIMATE_MODE_COOL:
            mode = 2
        elif mode == CLIMATE_MODE_AUTO:
            mode = 3

        message = cls(f"*#4*{zone}*#14*{temperature:04d}*{mode}##")
        message._human_readable_log = (
            f"Setting {zone_name} to {temperature_print}°C in mode '{mode_name}'."
        )
        return message
