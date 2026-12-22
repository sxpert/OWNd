from __future__ import annotations

from logging import Logger, getLogger
_logger: Logger = getLogger(__name__)

import asyncio

from .own_gateway import OWNGateway
from .own_session import OWNSession, SessionClosedError, SessionConnectionError

class OWNEventSession(OWNSession):
    # def __init__(self, gateway: OWNGateway, logger: Logger | None = None) -> None:
    #     super().__init__(gateway, "event", logger)
    def __init__(self, 
                 gateway: OWNGateway | None = None,
                 logger: Logger | None = None) -> None:
        super().__init__(gateway = gateway, connection_type = "event", logger = logger)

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
       
    async def get_next(self) -> str:
        """Return the next frame, reconnecting after transient disconnections."""
        failures = 0
        while True:
            if self._closed:
                raise SessionClosedError("Session has been closed")
            if not self._connected:
                try:
                    await self.connect(_reconnecting=True)
                except SessionConnectionError as err:
                    delay = min(self.BACKOFF_MAX, self.BACKOFF_INITIAL * 2 ** failures)
                    failures = min(failures + 1, 16)
                    self._logger.warning("%s; retrying in %ss", err, delay)
                    await self._wait_retry(delay)
                    continue
            try:
                return await self._get_next()
            except asyncio.CancelledError:
                await self._disconnect()
                raise
            except (OSError, EOFError, asyncio.IncompleteReadError, SessionConnectionError) as err:
                if self._closed:
                    raise SessionClosedError("Session has been closed") from err
                self._logger.warning("%s Event connection interrupted: %s", self.log_id, err)
                await self._disconnect()
                delay = min(self.BACKOFF_MAX, self.BACKOFF_INITIAL * 2 ** failures)
                failures = min(failures + 1, 16)
                await self._wait_retry(delay)
