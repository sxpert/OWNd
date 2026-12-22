from __future__ import annotations

import re

from ..own_message import OWNMessage

class OWNCommand(OWNMessage):
    """
    This class is a subclass of messages.
    All messages sent during a command session are commands.
    Dividing this in a subclass provides better clarity
    """

    WHO: int | None = None

    @classmethod
    def parse(cls, data: str) -> OWNCommand | None:
        from .own_lighting_command import OWNLightingCommand
        from .own_automation_command import OWNAutomationCommand
        from .own_heating_command import OWNHeatingCommand
        from .own_gateway_command import OWNGatewayCommand
        from .own_energy_command import OWNEnergyCommand
        from .own_dry_contact_command import OWNDryContactCommand


        _match = re.match(r"^\*#?(?P<who>\d+)\*.+##$", data)

        if _match:
            _who = int(_match.group("who"))

            if _who == 0:
                return cls(data)
            elif _who == 1:
                return OWNLightingCommand(data)
            elif _who == 2:
                return OWNAutomationCommand(data)
            elif _who == 3:  # Charges / Loads ?
                return cls(data)
            elif _who == 4:
                return OWNHeatingCommand(data)
            elif _who == 5:
                return cls(data)
            elif _who == 6:  # VDES
                return cls(data)
            elif _who == 7:
                return cls(data)
            elif _who == 9:
                return cls(data)
            elif _who == 13:
                return OWNGatewayCommand(data)
            elif _who == 14:
                return cls(data)
            elif _who == 15:
                return cls(data)
            elif _who == 16:
                return cls(data)
            elif _who == 17:
                return cls(data)
            elif _who == 18:
                return OWNEnergyCommand(data)
            elif _who == 22:
                return cls(data)
            elif _who == 24:
                return cls(data)
            elif _who == 25:
                _match = re.match(r"^\*.+\*(?P<where>\d+)##$", data)
                if _match is not None:
                    _where = _match.group("where")
                    if _where.startswith("2"):
                        return cls(data)
                    elif _where.startswith("3"):
                        return OWNDryContactCommand(data)
            elif _who > 1000:
                return cls(data)

        return None
