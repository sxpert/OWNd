from __future__ import annotations

from logging import Logger, getLogger
logger: Logger = getLogger(__name__)



from .own_event import OWNEvent
from .own_scenario_event import OWNScenarioEvent
from .own_lighting_event import OWNLightingEvent
from .own_automation_event import OWNAutomationEvent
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

def _cen_or_dry_contacts(data: str, match: re.Match[str]) -> OWNEvent:
    _gd = match.groupdict()
    _where = _gd['where']
    #_where = re.match(r"^\*.+\*(?P<where>\d+)##$", data).group("where")
    if _where.startswith("2"):
        return OWNCENPlusEvent(data)
    elif _where.startswith("3"):
        return OWNDryContactEvent(data)
    return OWNEvent(data, match)

from collections.abc import Callable

_OWN_EVENT_TYPES: list[ tuple[int, type[OWNEvent] | Callable[[str, re.Match[str]], OWNEvent]] ] = [
    ( 0, OWNScenarioEvent, ),
    ( 1, OWNLightingEvent, ),
    ( 2, OWNAutomationEvent, ),
    ( 4, OWNHeatingEvent, ),
    ( 5, OWNAlarmEvent, ),
    ( 9, OWNAuxEvent, ),
    ( 13, OWNGatewayEvent, ),
    ( 15, OWNCENEvent, ),
    ( 17, OWNSceneEvent, ),
    ( 18, OWNEnergyEvent, ),
    ( 25, _cen_or_dry_contacts, ),
]



def own_event_factory(data: str, match: re.Match[str]) -> OWNEvent:
    _gd = match.groupdict()
    # logger.debug(f"own_event_factory('{data}', {_gd})")

    # assume who is an integer as per the regexp
    _msg_who = int(_gd['who'])

    for _who, _call in _OWN_EVENT_TYPES:
        if _who == _msg_who:
            # logger.debug(f"who = {_msg_who} => {_call}")
            return _call(data, match)
        pass 

    return OWNEvent(data)

    # @classmethod
    # def parse(cls, data: str) -> OWNEvent | None:

    #     logger.debug(f"OWNEvent.parse('{data}')")

    #     _match = re.match(r"^\*#?(?P<who>\d+)\*.+##$", data)

    #     if _match:
    #         _who = int(_match.group("who"))

    #         if _who == 0:
    #             return OWNScenarioEvent(data)
    #         elif _who == 1:
    #             return OWNLightingEvent(data)
    #         elif _who == 2:
    #             return OWNAutomationEvent(data)
    #         elif _who == 4:
    #             return OWNHeatingEvent(data)
    #         elif _who == 5:
    #             return OWNAlarmEvent(data)
    #         elif _who == 9:
    #             return OWNAuxEvent(data)
    #         elif _who == 13:
    #             return OWNGatewayEvent(data)
    #         elif _who == 15:
    #             return OWNCENEvent(data)
    #         elif _who == 17:
    #             return OWNSceneEvent(data)
    #         elif _who == 18:
    #             return OWNEnergyEvent(data)
    #         elif _who == 25:
    #             _where = re.match(r"^\*.+\*(?P<where>\d+)##$", data).group("where")
    #             if _where.startswith("2"):
    #                 return OWNCENPlusEvent(data)
    #             elif _where.startswith("3"):
    #                 return OWNDryContactEvent(data)
    #         elif _who > 1000:
    #             return cls(data)

    #     return None
