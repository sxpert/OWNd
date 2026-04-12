from __future__ import annotations

from logging import Logger, getLogger
logger: Logger = getLogger(__name__)

from asyncio import sleep, IncompleteReadError

from .own_gateway import OWNGateway
from .own_session import OWNSession

class OWNEventSession(OWNSession):
    # def __init__(self, gateway: OWNGateway, logger: Logger | None = None) -> None:
    #     super().__init__(gateway, "event", logger)
    def __init__(self, logger: Logger | None = None) -> None:
        super().__init__("event", logger)

    @classmethod
    async def connect_to_gateway(cls: type[OWNEventSession], gateway: OWNGateway) -> OWNSession:
        """
        Establish an event-mode connection to the specified gateway.
        
        Args:
            gateway: The gateway to connect to
            
        Returns:
            An active OWNSession instance for the connected gateway
        """
        # connection: OWNEventSession = cls(gateway)
        connection: OWNEventSession = cls()
        connection.gateway = gateway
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
        
        except IncompleteReadError:
            self._logger.warning(f"{self.log_id} Connection interrupted, reconnecting...")
            await self.connect()
            return None
        except AttributeError:
            self._logger.exception(f"{self.log_id} Received data could not be parsed into a message:")
            await sleep(0)
            return None
        except ConnectionError:
            self._logger.exception(f"{self.log_id} Connection error:")
            await sleep(0)
            return None
        except Exception as e:
            self._logger.exception(e)  
            self._logger.exception(f"{self.log_id} Event session crashed.")
            await sleep(0)
            return None
