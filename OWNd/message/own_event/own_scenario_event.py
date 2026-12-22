from .own_event import OWNEvent

from re import Match

class OWNScenarioEvent(OWNEvent):
    WHO = 0

    _scenario: int | None
    _control_panel: str | None 

    def __init__(self, data: str, match: Match[str] | None = None) -> None:
        super().__init__(data, match)

        if isinstance(self._what, str) and self._what.isnumeric():
            self._scenario = int(self._what)
        elif isinstance(self._what, int):
            self._scenario = self._what
        else:
            raise ValueError(f"WHAT '{self._what}' is not a number - unable to set scenario")
        
        self._control_panel = self._where
        self._human_readable_log = f"Scenario {self._scenario} from control panel {self._control_panel} has been launched."  # pylint: disable=line-too-long

    @property
    def scenario(self) -> int:
        if self._scenario is not None:
            return self._scenario
        raise ValueError(f"SCENARIO should not be None")

    @property
    def control_panel(self) -> str:
        if self._control_panel:
            return self._control_panel
        raise ValueError(f"CONTROL_PANEL should not be None")

