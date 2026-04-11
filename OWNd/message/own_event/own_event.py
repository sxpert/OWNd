
import re

from ..own_message import OWNMessage


class OWNEvent(OWNMessage):
    """
    This class is a subclass of messages.
    All messages received during an event session are events.
    Dividing this in a subclass provides better clarity
    """

    @classmethod
    def parse(cls, data: str) -> OWNEvent | None:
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

        _match = re.match(r"^\*#?(?P<who>\d+)\*.+##$", data)

        if _match:
            _who = int(_match.group("who"))

            if _who == 0:
                return OWNScenarioEvent(data)
            elif _who == 1:
                return OWNLightingEvent(data)
            elif _who == 2:
                return OWNAutomationEvent(data)
            elif _who == 4:
                return OWNHeatingEvent(data)
            elif _who == 5:
                return OWNAlarmEvent(data)
            elif _who == 9:
                return OWNAuxEvent(data)
            elif _who == 13:
                return OWNGatewayEvent(data)
            elif _who == 15:
                return OWNCENEvent(data)
            elif _who == 17:
                return OWNSceneEvent(data)
            elif _who == 18:
                return OWNEnergyEvent(data)
            elif _who == 25:
                _where = re.match(r"^\*.+\*(?P<where>\d+)##$", data).group("where")
                if _where.startswith("2"):
                    return OWNCENPlusEvent(data)
                elif _where.startswith("3"):
                    return OWNDryContactEvent(data)
            elif _who > 1000:
                return cls(data)

        return None
