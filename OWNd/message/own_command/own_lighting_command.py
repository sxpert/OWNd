from .own_command import OWNCommand

from ..common.lighting import *

class OWNLightingCommand(OWNCommand):

    WHO = 1

    @classmethod
    def status(cls, where):
        message = cls(f"*#1*{where}##")
        message._human_readable_log = f"Requesting light or switch {message._where}{message._interface_log_text} status."
        return message

    @classmethod
    def get_brightness(cls, where):
        message = cls(f"*#1*{where}*1##")
        message._human_readable_log = f"Requesting light {message._where}{message._interface_log_text} brightness."
        return message

    @classmethod
    def get_pir_sensitivity(cls, where):
        message = cls(f"*#1*{where}*5##")
        message._human_readable_log = f"Requesting light/motion sensor {message._where}{message._interface_log_text} PIR sensitivity."
        return message

    @classmethod
    def get_illuminance(cls, where):
        message = cls(f"*#1*{where}*6##")
        message._human_readable_log = f"Requesting light/motion sensor {message._where}{message._interface_log_text} illuminance."
        return message

    @classmethod
    def get_motion_timeout(cls, where):
        message = cls(f"*#1*{where}*7##")
        message._human_readable_log = f"Requesting light/motion sensor {message._where}{message._interface_log_text} motion timeout."
        return message

    @classmethod
    def flash(cls, where, _freqency=0.5):
        if _freqency is not None and _freqency >= 0.5 and _freqency <= 5:
            _freqency = round(_freqency * 2) / 2
        else:
            _freqency = 0.5
        _what = int((_freqency / 0.5) + 19)
        message = cls(f"*1*{_what}*{where}##")
        message._human_readable_log = f"Flashing light {message._where}{message._interface_log_text} every {_freqency}s."
        return message

    @classmethod
    def switch_on(cls, where, _transition=None):
        if _transition is not None and _transition >= 0 and _transition <= 255:
            message = cls(f"*1*1#{_transition}*{where}##")
            message._human_readable_log = f"Switching ON light {message._where}{message._interface_log_text} with transition speed {_transition}."
        else:
            message = cls(f"*1*1*{where}##")
            message._human_readable_log = f"Switching ON light or switch {message._where}{message._interface_log_text}."
        return message

    @classmethod
    def switch_off(cls, where, _transition=None):
        if _transition is not None and _transition >= 0 and _transition <= 255:
            message = cls(f"*1*0#{_transition}*{where}##")
            message._human_readable_log = f"Switching OFF light {message._where}{message._interface_log_text} with transition speed {_transition}."
        else:
            message = cls(f"*1*0*{where}##")
            message._human_readable_log = f"Switching OFF light or switch {message._where}{message._interface_log_text}."
        return message

    @classmethod
    def set_brightness(cls, where, _level=30, _transition=0):
        command_level = int(_level) + 100
        transition_speed = _transition if _transition >= 0 and _transition <= 255 else 0
        message = cls(f"*#1*{where}*#1*{command_level}*{transition_speed}##")
        message._human_readable_log = (
            f"Setting light {message._where}{message._interface_log_text} brightness to {_level}% with transition speed {transition_speed}."  # pylint: disable=line-too-long
            if transition_speed > 0
            else f"Setting light {message._where}{message._interface_log_text} brightness to {_level}%."
        )
        return message
