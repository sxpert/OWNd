from __future__ import annotations

from asyncio import IncompleteReadError
import logging
from typing import TYPE_CHECKING

from .own_gateway import OWNGateway
from .own_session import OWNSession

if TYPE_CHECKING:
    from .message import OWNMessage

class OWNEventSession(OWNSession):
    def __init__(self, gateway: OWNGateway, logger: logging.Logger | None = None) -> None:
        super().__init__(gateway=gateway, connection_type="event", logger=logger)

    @classmethod
    async def connect_to_gateway(cls: type[OWNEventSession], gateway: OWNGateway) -> OWNSession:
        """
        Establish an event-mode connection to the specified gateway.
        
        Args:
            gateway: The gateway to connect to
            
        Returns:
            An active OWNSession instance for the connected gateway
        """
        connection: OWNEventSession = cls(gateway)
        await connection.connect()
        return connection

    async def get_next(self) -> OWNMessage | str | None:
        """
        Acts as an entry point to read messages on the event bus.
        It will read one frame and return it as an OWNMessage object
        """
        from .message import OWNMessage
        try:
        
            msg_str: str = await self._recv()
            _message: OWNMessage | None = OWNMessage.parse(msg_str)
            return _message if _message else msg_str
        
        except IncompleteReadError:
            self._logger.warning(
                "%s Connection interrupted, reconnecting...", self._gateway.log_id
            )
            await self.connect()
            return None
        except AttributeError:
            self._logger.exception(
                "%s Received data could not be parsed into a message:",
                self._gateway.log_id,
            )
            return None
        except ConnectionError:
            self._logger.exception("%s Connection error:", self._gateway.log_id)
            return None
        except Exception:  
            self._logger.exception("%s Event session crashed.", self._gateway.log_id)
            return None
