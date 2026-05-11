from __future__ import annotations

from asyncio import IncompleteReadError
import logging

from .own_gateway import OWNGateway
from .own_session import OWNSession
# from .message.own_message import OWNMessage
from .message.own_signaling import  OWNSignaling
from .message.own_message_factory import message_factory


class OWNCommandSession(OWNSession):
    # def __init__(self, gateway: OWNGateway, logger: logging.Logger | None = None) -> None:
    #     super().__init__(gateway, "command", logger)
    def __init__(self, logger: logging.Logger | None = None) -> None:
        super().__init__("command", logger)

    @classmethod
    async def send_to_gateway(cls: type[OWNCommandSession], message: str, gateway: OWNGateway) -> OWNSession:
        # connection: OWNCommandSession = cls(gateway)
        connection: OWNCommandSession = cls()
        connection.gateway = gateway
        await connection.connect()
        await connection.send(message)
        return connection

    @classmethod
    async def connect_to_gateway(cls: type[OWNCommandSession], gateway: OWNGateway) -> OWNSession:
        # connection: OWNCommandSession = cls(gateway)
        connection: OWNCommandSession = cls()
        connection.gateway = gateway
        await connection.connect()
        return connection

    async def send(self: OWNCommandSession, message: str, is_status_request: bool = False, attempt: int = 1) -> None:
        """Send the attached message on an existing 'command' connection,
        actively reconnecting it if it had been reset."""

        try:

            await self._send(message)
            msg_str: str = await self._recv()
            resulting_message = message_factory(msg_str)
            #resulting_message: OWNMessage | None = OWNMessage.parse(msg_str)

            while not isinstance(resulting_message, OWNSignaling):
                self._logger.debug(f"{self.log_id} Message '{message}' received response '{resulting_message}'.")
                msg_str = await self._recv()
                resulting_message = message_factory(msg_str)
                #resulting_message = OWNMessage.parse(msg_str)

            if resulting_message.is_nack():

                if attempt <= 2:
                    self._logger.error(f"{self.log_id} Could not send message '{message}'. Retrying ({attempt})...")
                    return await self.send(message, is_status_request, attempt + 1)
                else:
                    self._logger.error(f"{self.log_id} Could not send message '{message}'. No more retries.")

            elif resulting_message.is_ack():
                self._logger.log(logging.DEBUG if is_status_request else logging.INFO,
                                 f"{self.log_id} Message '{message}' was successfully sent.")
                    
        except (ConnectionResetError, IncompleteReadError):
            self._logger.debug(f"{self.log_id} Command session connection reset, retrying...")
            await self.connect()
            await self.send(message=message, is_status_request=is_status_request)
        except Exception:  # pylint: disable=broad-except
            self._logger.exception(f"{self.log_id} Command session crashed.")


# Traceback (most recent call last):
#   File "/home/sxpert/ha-exec/lib/python3.13/site-packages/OWNd/connection.py", line 707, in send
#     raw_response = await self._stream_reader.readuntil(OWNSession.SEPARATOR)
#                    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#   File "/usr/lib/python3.13/asyncio/streams.py", line 674, in readuntil
#     raise exceptions.IncompleteReadError(chunk, None)
# asyncio.exceptions.IncompleteReadError: 0 bytes read on a total of undefined expected bytes

# During handling of the above exception, another exception occurred:
