from __future__ import annotations

from logging import Logger, getLogger
logger: Logger = getLogger(__name__)

from asyncio import sleep, IncompleteReadError

from .own_gateway import OWNGateway
from .own_session import OWNSession

class OWNEventSession(OWNSession):
    def __init__(self, gateway: OWNGateway | None, logger: Logger | None = None) -> None:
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

    async def _get_next(self: OWNEventSession) -> str:
        msg_str: str = await self._recv()
        return msg_str
       
    async def get_next(self) -> str | None:
        """
        Acts as an entry point to read messages on the event bus.
        It will read one frame and return it as an OWNMessage object
        """
        try:
        
            return await self._get_next()
            msg_str: str = await self._recv()
            logger.critical(f"OWNEventSession received message '{msg_str}' - calling OWNMessage.parse")
            # _message: OWNMessage | None = OWNMessage.parse(msg_str)
            _message: object = message_factory(msg_str)
            logger.critical(f"OWNMessage.parse returned {_message.__class__.__name__} {_message}")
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
            await sleep(0)
            return None
        except ConnectionError:
            self._logger.exception("%s Connection error:", self._gateway.log_id)
            await sleep(0)
            return None
        except Exception as e:
            self._logger.exception(e)  
            self._logger.exception("%s Event session crashed.", self._gateway.log_id)
            await sleep(0)
            return None
