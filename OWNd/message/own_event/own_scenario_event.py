from .own_event import OWNEvent

class OWNScenarioEvent(OWNEvent):
    def __init__(self, data: str) -> None:
        super().__init__(data)

        self._scenario = self._what
        self._control_panel = self._where
        self._human_readable_log = f"Scenario {self._scenario} from control panel {self._control_panel} has been launched."  # pylint: disable=line-too-long

    @property
    def scenario(self) -> int:
        return self._scenario

    @property
    def control_panel(self) -> str:
        return self._control_panel

