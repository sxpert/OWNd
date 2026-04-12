from __future__ import annotations

from logging import Logger, getLogger
logger: Logger = getLogger(__name__)

from .own_command import OWNCommand
from .own_lighting_command import OWNLightingCommand
from .own_automation_command import OWNAutomationCommand
from .own_heating_command import OWNHeatingCommand
from .own_gateway_command import OWNGatewayCommand
from .own_energy_command import OWNEnergyCommand
from .own_dry_contact_command import OWNDryContactCommand

import re

from ..own_message_factory_type import OWNMsgFactory

from ..own_message import OWNMessage
class _CENPlus_DryContacts(OWNMsgFactory):
    WHO = 25

    @classmethod
    def factory(cls: type[_CENPlus_DryContacts], data: str, match: re.Match[str]) -> OWNCommand | None:

        _gd = match.groupdict()
        _where = _gd['where']
        #_where = re.match(r"^\*.+\*(?P<where>\d+)##$", data).group("where")
        logger.debug(f"CENPlus or DryContacts {_where}")

        if _where.startswith("2"):
            # return OWNCENPlusEvent(data)
            return OWNCommand(data, match)
        elif _where.startswith("3"):
            return OWNDryContactCommand(data, match)
        return OWNCommand(data, match)

            #     _where = re.match(r"^\*.+\*(?P<where>\d+)##$", data).group("where")
            #     if _where.startswith("2"):
            #         return cls(data)
            #     elif _where.startswith("3"):
            #         return OWNDryContactCommand(data)
            # elif _who > 1000:
            #     return cls(data)


tOWNCommand = type[OWNCommand]
tOWNMsgFactory = type[OWNMsgFactory]

_OWN_COMMAND_TYPES: list[ tOWNCommand | tOWNMsgFactory ] = [
    OWNLightingCommand,     #  1
    OWNAutomationCommand,   #  2
                            #  3 - loads
    OWNHeatingCommand,      #  4
                            #  5
                            #  6 - VDES
                            #  7 - AV
                            #  9
    OWNGatewayCommand,      # 13
                            # 14
                            # 15
                            # 16
                            # 17
    OWNEnergyCommand,       # 18
                            # 22
                            # 23
                            # 24
    _CENPlus_DryContacts,   #25
    #1001
    #1004
    #1013
    #1018
]

def own_command_factory(data: str, match: re.Match[str]) -> OWNCommand:
    _gd = match.groupdict()

    # assume who is an integer as per the regexp
    _msg_who = int(_gd['who'])

    for factory in _OWN_COMMAND_TYPES:
        who_value = getattr(factory, 'WHO', None)
        if who_value is None:
            raise AttributeError(f"missing WHO attribute in {factory}")
        if who_value == _msg_who:
            if issubclass(factory, OWNMsgFactory) and hasattr(factory, 'factory'):
                factory_func = getattr(factory, 'factory', None) 
                if callable(factory_func):
                    _msg =  factory.factory(data, match) 
                    if _msg is not None:
                        return _msg # pyright: ignore[reportReturnType]
                raise RuntimeError(f"Unable to create message for {_gd}")

            if issubclass(factory, OWNMessage):
                return factory(data, match)
    return OWNCommand(data)
