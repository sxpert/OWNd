from __future__ import annotations

from logging import Logger, getLogger
logger: Logger = getLogger(__name__)

from .own_event import OWNEvent
from .own_scenario_event import OWNScenarioEvent
from .own_lighting_event import OWNLightingEvent
from .own_automation_event import OWNAutomationEvent
from .own_load_management import OWNLoadManagement
from .own_heating_event import OWNHeatingEvent
from .own_alarm_event import OWNAlarmEvent
from .own_aux_event import OWNAuxEvent
from .own_gateway_event import OWNGatewayEvent
from .own_cen_event import OWNCENEvent
from .own_scene_event import OWNSceneEvent
from .own_energy_event import OWNEnergyEvent
from .own_cen_plus_event import OWNCENPlusEvent
from .own_dry_contact_event import OWNDryContactEvent

import re

from ..own_message_factory_type import OWNMsgFactory

from ..own_message import OWNMessage
class _CENPlus_DryContacts(OWNMsgFactory):
    WHO = 25

    @classmethod
    def factory(cls: type[_CENPlus_DryContacts], data: str, match: re.Match[str]) -> OWNEvent | None:

        _gd = match.groupdict()
        _where = _gd['where']
        #_where = re.match(r"^\*.+\*(?P<where>\d+)##$", data).group("where")
        logger.debug(f"CENPlus or DryContacts {_where}")

        if _where.startswith("2"):
            return OWNCENPlusEvent(data, match)
        elif _where.startswith("3"):
            return OWNDryContactEvent(data, match)
        return OWNEvent(data, match)

from collections.abc import Callable

tOWNEvent = type[OWNEvent]
tOWNMsgFactory = type[OWNMsgFactory]
tCall = Callable[ [str, re.Match[str]], OWNEvent ]

_OWN_EVENT_TYPES: list[ tOWNEvent | tOWNMsgFactory ] = [
    OWNScenarioEvent,
    OWNLightingEvent,
    OWNAutomationEvent,
    OWNLoadManagement,
    OWNHeatingEvent,
    OWNAlarmEvent,
    OWNAuxEvent,
    OWNGatewayEvent,
    OWNCENEvent,
    OWNSceneEvent,
    OWNEnergyEvent,
    _CENPlus_DryContacts,
]

def own_event_factory(data: str, match: re.Match[str]) -> OWNEvent:
    _gd = match.groupdict()

    # assume who is an integer as per the regexp
    _msg_who = int(_gd['who'])

    for factory in _OWN_EVENT_TYPES:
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
    return OWNEvent(data)
