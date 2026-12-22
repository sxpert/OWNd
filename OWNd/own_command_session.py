from __future__ import annotations

import asyncio
import logging

from .own_gateway import OWNGateway
from .own_session import OWNSession, SessionClosedError, SessionConnectionError, SessionError
from .message.own_command.own_command import OWNCommand
# from .message.own_message import OWNMessage
from .message.own_signaling import  OWNSignaling
from .message.own_message_factory import message_factory
from .message.own_message_regexp import (
    MSG_RE_ACK,
    MSG_RE_COMMAND_SESSION,
    MSG_RE_EVENT_SESSION,
    MSG_RE_NACK,
    MSG_RE_NONCE,
    MSG_RE_SHA,
)


class CommandRejectedError(SessionError):
    """The gateway rejected a command."""


class CommandDeliveryUncertainError(SessionError):
    """The command may have been executed, but its result was not received."""


class OWNCommandSession(OWNSession):
    RESPONSE_TIMEOUT = 15
    # def __init__(self, gateway: OWNGateway, logger: logging.Logger | None = None) -> None:
    #     super().__init__(gateway, "command", logger)
    def __init__(self,
                 gateway: OWNGateway | None = None, 
                 logger: logging.Logger | None = None) -> None:
        super().__init__(gateway = gateway, connection_type = "command", logger = logger)
        self._send_lock = asyncio.Lock()

    @classmethod
    async def send_to_gateway(cls: type[OWNCommandSession], message: str | OWNCommand, gateway: OWNGateway) -> OWNSession:
        # connection: OWNCommandSession = cls(gateway)
        connection: OWNCommandSession = cls()
        connection.gateway = gateway
        await connection.connect()
        try:
            await connection.send(message)
        except BaseException:
            await connection.close()
            raise
        return connection

    @classmethod
    async def connect_to_gateway(cls: type[OWNCommandSession], gateway: OWNGateway) -> OWNSession:
        # connection: OWNCommandSession = cls(gateway)
        connection: OWNCommandSession = cls()
        connection.gateway = gateway
        await connection.connect()
        return connection

    async def send(self: OWNCommandSession, message: str | OWNCommand, is_status_request: bool = False, attempt: int = 1) -> None:
        """Send once; never replay a command whose delivery is uncertain."""
        del attempt
        if not isinstance(message, (str, OWNCommand)):  # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError("message must be a string or OWNCommand")
        raw_message = str(message)
        async with self._send_lock:
            if self._closed:
                raise SessionClosedError("Session has been closed")
            if not self._connected:
                await self.connect(_reconnecting=True)
            try:
                await asyncio.wait_for(self._send(raw_message), timeout=self.RESPONSE_TIMEOUT)
                response = await asyncio.wait_for(self._read_response(), timeout=self.RESPONSE_TIMEOUT)
                if response.is_nack():
                    raise CommandRejectedError(f"{self.log_id} Command was rejected")
                if not response.is_ack():
                    raise CommandDeliveryUncertainError(f"{self.log_id} Unexpected command response")
            except asyncio.CancelledError:
                await self._disconnect()
                raise
            except (OSError, EOFError, asyncio.IncompleteReadError, asyncio.TimeoutError, SessionConnectionError) as err:
                await self._disconnect()
                raise CommandDeliveryUncertainError(
                    f"{self.log_id} Command delivery could not be confirmed"
                ) from err
            except CommandDeliveryUncertainError:
                await self._disconnect()
                raise
            except CommandRejectedError:
                raise
            except BaseException:
                await self._disconnect()
                raise
            self._logger.log(
                logging.DEBUG if is_status_request else logging.INFO,
                "%s Message `%s` was acknowledged.", self.log_id, raw_message,
            )

    async def _read_response(self) -> OWNSignaling:
        while True:
            raw = await self._recv()
            if any(pattern.fullmatch(raw) for pattern in (
                MSG_RE_ACK, MSG_RE_NACK, MSG_RE_NONCE, MSG_RE_SHA,
                MSG_RE_COMMAND_SESSION, MSG_RE_EVENT_SESSION,
            )):
                response = message_factory(raw)
                if isinstance(response, OWNSignaling):
                    return response
                raise SessionError("Invalid command-session signaling response")
            self._logger.debug("%s Received command response frame", self.log_id)


# Traceback (most recent call last):
#   File "/home/sxpert/ha-exec/lib/python3.13/site-packages/OWNd/connection.py", line 707, in send
#     raw_response = await self._stream_reader.readuntil(OWNSession.SEPARATOR)
#                    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#   File "/usr/lib/python3.13/asyncio/streams.py", line 674, in readuntil
#     raise exceptions.IncompleteReadError(chunk, None)
# asyncio.exceptions.IncompleteReadError: 0 bytes read on a total of undefined expected bytes

# During handling of the above exception, another exception occurred:
