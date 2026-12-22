""" This module handles TCP connections to the OpenWebNet gateway """

from __future__ import annotations

import asyncio
import hmac
import hashlib
import string
import random
import logging

from .message.own_message import OWNMessage
from .message.own_signaling import OWNSignaling


from .own_gateway import OWNGateway

from .message.own_message_factory import message_factory

class MissingGatewayError(Exception):
    pass


class SessionError(Exception):
    """A session could not be established or used."""


class SessionConnectionError(SessionError, OSError):
    """The gateway could not be reached or the connection was interrupted."""


class SessionNegotiationError(SessionError):
    """The gateway refused or failed session negotiation."""


class SessionAuthenticationError(SessionNegotiationError):
    """The gateway rejected or requires authentication."""


class SessionClosedError(SessionError):
    """The session was closed by its caller."""


class OWNSession:
    """Connection to OpenWebNet gateway"""

    SEPARATOR = "##".encode()
    CONNECT_TIMEOUT = 10
    NEGOTIATION_TIMEOUT = 15
    CLOSE_TIMEOUT = 5
    RETRY_LIMIT = 5
    BACKOFF_INITIAL = 1
    BACKOFF_MAX = 30

    # annotations for stream reader/writer:
    _stream_reader: asyncio.StreamReader | None
    _stream_writer: asyncio.StreamWriter | None

    _gateway: OWNGateway | None

    # def __init__(self: OWNSession, 
    #              gateway: OWNGateway,
    #              connection_type: str = "test",
    #              logger: logging.Logger | None = None) -> None:
    def __init__(self: OWNSession, 
                 gateway: OWNGateway | None = None,
                 connection_type: str = "test",
                 logger: logging.Logger | None = None) -> None:
        """Initialize the class
        Arguments:
        gateway: OpenWebNet gateway instance
        connection_type: used when logging to identify this session - defaults to 'test'
        logger: instance of logging - one will be provided if missing
        """
        
        self._gateway = gateway

        self._type = connection_type.lower()
        self._logger = logger if logger is not None else logging.getLogger(__name__)


        # init them to None:
        self._stream_reader = None
        self._stream_writer = None
        self._connected = False
        self._closed = False
        self._closed_event = asyncio.Event()

    @property
    def gateway(self) -> OWNGateway:
        if self._gateway:
            return self._gateway
        raise MissingGatewayError()

    @gateway.setter
    def gateway(self, gateway: OWNGateway) -> None:
        self._gateway = gateway

    @property
    def log_id(self: OWNSession) -> str:
        return self.gateway.log_id

    # password is a property inside OWNGateway... right?
    #@property
    #def password(self) -> str:
    #    return str(self._password)
    #@password.setter
    #def password(self, password: str) -> None:
    #    self._password = password

    @property
    def logger(self) -> logging.Logger:
        return self._logger

    @logger.setter
    def logger(self, logger: logging.Logger) -> None:
        self._logger = logger

    @property
    def connection_type(self) -> str:
        return self._type

    @connection_type.setter
    def connection_type(self, connection_type: str) -> None:
        self._type = connection_type.lower()

    #==============================================================================================
    #
    #
    #
    #==============================================================================================

    @classmethod
    async def test_gateway(cls, gateway: OWNGateway) -> dict[str, bool | str | None] | None:
        connection = cls()
        connection.gateway = gateway
        return await connection.test_connection()

    async def test_connection(self) -> dict[str, bool | str | None] | None:
        try:
            return await self.connect()
        except SessionAuthenticationError as err:
            return {"Success": False, "Message": str(err)}
        except SessionNegotiationError as err:
            return {"Success": False, "Message": str(err)}
        finally:
            await self.close()

    #==============================================================================================
    #
    #
    #
    #==============================================================================================

    async def connect(self, *, _reconnecting: bool = False) -> dict[str, bool | str | None]:
        gateway = self.gateway
        if not _reconnecting:
            self._closed = False
            self._closed_event.clear()
        if self._closed:
            raise SessionClosedError("Session has been closed")
        await self._disconnect()
        for attempt in range(self.RETRY_LIMIT):
            try:
                if self._closed:
                    raise SessionClosedError("Session has been closed")
                self._stream_reader, self._stream_writer = await asyncio.wait_for(
                    asyncio.open_connection(gateway.address, gateway.port),
                    timeout=self.CONNECT_TIMEOUT,
                )
                result = await asyncio.wait_for(
                    self._negotiate(), timeout=self.NEGOTIATION_TIMEOUT
                )
                if self._closed:
                    raise SessionClosedError("Session has been closed")
                if result.get("Success") is not True:
                    reason = str(result.get("Message") or "negotiation_failed")
                    if reason in ("password_required", "password_error"):
                        raise SessionAuthenticationError(reason)
                    raise SessionNegotiationError(reason)
                self._connected = True
                return result
            except (OSError, EOFError, asyncio.IncompleteReadError, asyncio.TimeoutError) as err:
                await self._disconnect()
                if self._closed:
                    raise SessionClosedError("Session has been closed") from err
                if attempt + 1 == self.RETRY_LIMIT:
                    raise SessionConnectionError(
                        f"{gateway.log_id} {self._type} connection failed after {self.RETRY_LIMIT} attempts"
                    ) from err
                delay = min(self.BACKOFF_MAX, self.BACKOFF_INITIAL * 2 ** attempt)
                self._logger.warning(
                    "%s %s connection failed (%s); retrying in %ss",
                    gateway.log_id, self._type, err, delay,
                )
                await self._wait_retry(delay)
            except BaseException:
                await self._disconnect()
                raise
        raise SessionConnectionError("No connection attempts configured")


    async def _send(self: OWNSession, data: bytes | str) -> int:
        raw_data: bytes
        if type(data) is str:
            raw_data = data.encode()
        elif type(data) is bytes:
            raw_data = data
        else:
            raise AttributeError(f"Invalid data type ({type(data)}) - expected str or bytes")
        self._logger.debug(f"> {raw_data}")
        if self._stream_writer:
            self._stream_writer.write(raw_data)
            await self._stream_writer.drain()
            return len(raw_data)
        raise SessionConnectionError("Cannot send without an open stream")

    async def _recv(self: OWNSession) -> str:
        if self._stream_reader:
            raw_data: bytes = await self._stream_reader.readuntil(OWNSession.SEPARATOR)
            self._logger.debug(f"< {raw_data}")
            return raw_data.decode()
        
        raise SessionConnectionError("Cannot receive without an open stream")


    async def close(self: OWNSession) -> None:
        """Closes the connection to the OpenWebNet gateway"""
        self._closed = True
        self._closed_event.set()
        await self._disconnect()

    async def _wait_retry(self, delay: float) -> None:
        try:
            await asyncio.wait_for(self._closed_event.wait(), timeout=delay)
        except asyncio.TimeoutError:
            return
        raise SessionClosedError("Session has been closed")

    async def _disconnect(self) -> None:
        self._connected = False
        writer = self._stream_writer
        self._stream_reader = None
        self._stream_writer = None
        if writer is not None:
            writer.close()
            try:
                await asyncio.wait_for(writer.wait_closed(), timeout=self.CLOSE_TIMEOUT)
            except (OSError, asyncio.TimeoutError) as err:
                self._logger.debug("Error closing %s session: %s", self._type, err)

    #==============================================================================================
    #
    #
    #
    #==============================================================================================

    async def _negotiate(self: OWNSession) -> dict[str, bool | str | None]:
        type_id = 0 if self._type == "command" else 1
        error = False
        error_message = None

        if self._gateway is None:
            raise RuntimeError("No gateway")

        self._logger.debug(
            "%s Negotiating %s session.", self._gateway.log_id, self._type
        )

        await self._send(f"*99*{type_id}##")

        msg_str: str = await self._recv()
        resulting_message = message_factory(msg_str)
        if not isinstance(resulting_message, OWNSignaling) or not resulting_message.is_ack():
            return {"Success": False, "Message": "connection_refused"}

        msg_str = await self._recv()
        resulting_message = message_factory(msg_str)
        if isinstance(resulting_message, OWNSignaling):
            #resulting_message = OWNSignaling(msg_str)
            if resulting_message.is_nack():
                error = True
                error_message = "negotiation_refused"
                self._logger.debug(
                    "%s Reply: `%s`", self._gateway.log_id, resulting_message
                )
                self._logger.error(
                    "%s Error while opening %s session.", self._gateway.log_id, self._type
                )
            elif resulting_message.is_sha():
                self._logger.debug(
                    "%s Received SHA challenge: `%s`",
                    self._gateway.log_id,
                    resulting_message,
                )
                if self._gateway.password is None:
                    error = True
                    error_message = "password_required"
                    self._logger.warning(
                        "%s Connection requires a password but none was provided.",
                        self._gateway.log_id,
                    )
                    await self._send("*#*0##")
                else:
                    method = "sha"
                    if resulting_message.is_sha_1():
                        # self._logger.debug("%s Detected SHA-1 method.", self._gateway.log_id)
                        method = "sha1"
                    elif resulting_message.is_sha_256():
                        # self._logger.debug("%s Detected SHA-256 method.", self._gateway.log_id)
                        method = "sha256"
                    self._logger.debug(
                        "%s Accepting %s challenge, initiating handshake.",
                        self._gateway.log_id,
                        method,
                    )
                    await self._send("*#*1##")
                    msg_str = await self._recv()
                    resulting_message = message_factory(msg_str)
                    #resulting_message = OWNSignaling(msg_str)
                    if isinstance(resulting_message, OWNSignaling) and resulting_message.is_nonce():
                        server_random_string_ra = resulting_message.nonce
                        # self._logger.debug("%s Received Ra.", self._gateway.log_id)
                        key = "".join(random.choices(string.digits, k=56))
                        client_random_string_rb = self._hex_string_to_int_string(
                            hmac.new(key=key.encode(), digestmod=method).hexdigest()
                        )
                        # self._logger.debug("%s Generated Rb.", self._gateway.log_id)
                        hashed_password = (
                            f"*#{client_random_string_rb}*"
                            f"{self._encode_hmac_password(method=method, 
                                                          password=self._gateway.password, 
                                                          nonce_a=server_random_string_ra, 
                                                          nonce_b=client_random_string_rb)}##"
                        )
                        self._logger.debug(
                            "%s Sending %s session password.",
                            self._gateway.log_id,
                            self._type,
                        )
                        await self._send(hashed_password)
                        try:
                            msg_str = await asyncio.wait_for(self._recv(), timeout=5)
                            resulting_message = message_factory(msg_str)
                            if isinstance(resulting_message, OWNSignaling):
                                if resulting_message.is_nack():
                                    error = True
                                    error_message = "password_error"
                                    self._logger.error(
                                        "%s Password error while opening %s session.",
                                        self._gateway.log_id,
                                        self._type,
                                    )
                                elif resulting_message.is_nonce():
                                    # self._logger.debug(
                                    #     "%s Received HMAC response.", self._gateway.log_id
                                    # )
                                    hmac_response = resulting_message.nonce
                                    if hmac_response == self._decode_hmac_response(
                                        method=method,
                                        password=self._gateway.password,
                                        nonce_a=server_random_string_ra,
                                        nonce_b=client_random_string_rb,
                                    ):
                                        # self._logger.debug(
                                        #     "%s Server identity confirmed.", self._gateway.log_id
                                        # )
                                        await self._send("*#*1##")
                                        self._logger.debug(
                                            "%s Session established successfully.", self._gateway.log_id
                                        )
                                    else:
                                        self._logger.error(
                                            "%s Server identity could not be confirmed.",
                                            self._gateway.log_id,
                                        )
                                        await self._send("*#*0##")
                                        error = True
                                        error_message = "negociation_error"
                                        self._logger.error(
                                            "%s Error while opening %s session: HMAC authentication failed.",
                                            self._gateway.log_id,
                                            self._type,
                                        )
                                else:
                                    error = True
                                    error_message = "negotiation_failed"
                            else:
                                error = True
                                error_message = "negotiation_failed"
                        except (asyncio.IncompleteReadError, asyncio.TimeoutError):
                            raise
                    else:
                        error = True
                        error_message = "negotiation_failed"
            elif resulting_message.is_nonce():
                self._logger.debug(
                    "%s Received nonce: `%s`", self._gateway.log_id, resulting_message
                )
                if self._gateway.password is not None:
                    hashed_password: str = f"*#{self._get_own_password(self._gateway.password, resulting_message.nonce)}##"
                    self._logger.debug(
                        "%s Sending %s session password.", self._gateway.log_id, self._type
                    )
                    await self._send(hashed_password)
                    msg_str = await self._recv()
                    resulting_message: OWNMessage | None = message_factory(msg_str)
                    if isinstance(resulting_message, OWNSignaling):
                        #resulting_message = OWNSignaling(msg_str)
                        # self._logger.debug("%s Reply: `%s`", self._gateway.log_id, resulting_message)
                        if resulting_message.is_nack():
                            error = True
                            error_message = "password_error"
                            self._logger.error(
                                "%s Password error while opening %s session.",
                                self._gateway.log_id,
                                self._type,
                            )
                        elif resulting_message.is_ack():
                            self._logger.debug(
                                "%s %s session established successfully.",
                                self._gateway.log_id,
                                self._type.capitalize(),
                            )
                        else:
                            error = True
                            error_message = "negotiation_failed"
                    else: 
                        error = True
                        error_message = "negotiation_failed"
                else:
                    error = True
                    error_message = "password_error"
                    self._logger.error(
                        "%s Connection requires a password but none was provided for %s session.",
                        self._gateway.log_id,
                        self._type,
                    )
            elif resulting_message.is_ack():
                # self._logger.debug("%s Reply: `%s`", self._gateway.log_id, resulting_message)
                self._logger.debug(
                    "%s %s session established successfully.",
                    self._gateway.log_id,
                    self._type.capitalize(),
                )
            else:
                error = True
                error_message = "negotiation_failed"
        else:
            error = True
            error_message = "negotiation_failed"
            self._logger.debug(
                "%s Unexpected message during negotiation: %s",
                self._gateway.log_id,
                resulting_message,
            )

        return_data: dict[str, bool | str | None ] = {"Success": not error, "Message": error_message}
        return return_data

    #==============================================================================================
    #
    #
    #
    #==============================================================================================

    def _get_own_password(self: OWNSession, 
                          password: str, 
                          nonce: str, 
                          test: bool = False) -> int:
        """
        Homegrown Bticino password crypto
        """

        start:     bool = True
        num1:      int = 0
        num2:      int = 0
        _password: int = int(password, 10)

        if test:
            print("password: %08x" % (_password))
        for character in nonce:
            if character != "0":
                if start:
                    num2 = _password
                start = False
            if test:
                print("c: %s num1: %08x num2: %08x" % (character, num1, num2))
            if character == "1":
                num1 = (num2 & 0xFFFFFF80) >> 7
                num2 = num2 << 25
            elif character == "2":
                num1 = (num2 & 0xFFFFFFF0) >> 4
                num2 = num2 << 28
            elif character == "3":
                num1 = (num2 & 0xFFFFFFF8) >> 3
                num2 = num2 << 29
            elif character == "4":
                num1 = num2 << 1
                num2 = num2 >> 31
            elif character == "5":
                num1 = num2 << 5
                num2 = num2 >> 27
            elif character == "6":
                num1 = num2 << 12
                num2 = num2 >> 20
            elif character == "7":
                num1 = (
                    num2 & 0x0000FF00
                    | ((num2 & 0x000000FF) << 24)
                    | ((num2 & 0x00FF0000) >> 16)
                )
                num2 = (num2 & 0xFF000000) >> 8
            elif character == "8":
                num1 = (num2 & 0x0000FFFF) << 16 | (num2 >> 24)
                num2 = (num2 & 0x00FF0000) >> 8
            elif character == "9":
                num1 = ~num2
            else:
                num1 = num2

            num1 &= 0xFFFFFFFF
            num2 &= 0xFFFFFFFF
            if character not in "09":
                num1 |= num2
            if test:
                print("     num1: %08x num2: %08x" % (num1, num2))
            num2 = num1
        return num1

    def _encode_hmac_password(self: OWNSession, 
                              method: str, 
                              password: str, 
                              nonce_a: str, 
                              nonce_b: str) -> str | None:
        message: str
        if method == "sha1":
            message = (
                self._int_string_to_hex_string(nonce_a)
                + self._int_string_to_hex_string(nonce_b)
                + "736F70653E"
                + "636F70653E"
                + hashlib.sha1(password.encode()).hexdigest()
            )
            return self._hex_string_to_int_string(
                hashlib.sha1(message.encode()).hexdigest()
            )
        elif method == "sha256":
            message = (
                self._int_string_to_hex_string(nonce_a)
                + self._int_string_to_hex_string(nonce_b)
                + "736F70653E"
                + "636F70653E"
                + hashlib.sha256(password.encode()).hexdigest()
            )
            return self._hex_string_to_int_string(
                hashlib.sha256(message.encode()).hexdigest()
            )
        else:
            return None

    def _decode_hmac_response(self: OWNSession, 
                              method: str, 
                              password: str, 
                              nonce_a: str, 
                              nonce_b: str) -> str | None:
        message: str
        if method == "sha1":
            message = (
                self._int_string_to_hex_string(nonce_a)
                + self._int_string_to_hex_string(nonce_b)
                + hashlib.sha1(password.encode()).hexdigest()
            )
            return self._hex_string_to_int_string(
                hashlib.sha1(message.encode()).hexdigest()
            )
        elif method == "sha256":
            message = (
                self._int_string_to_hex_string(nonce_a)
                + self._int_string_to_hex_string(nonce_b)
                + hashlib.sha256(password.encode()).hexdigest()
            )
            return self._hex_string_to_int_string(
                hashlib.sha256(message.encode()).hexdigest()
            )
        else:
            return None

    def _int_string_to_hex_string(self: OWNSession, int_string: str) -> str:
        hex_string: str = ""
        for i in range(0, len(int_string), 2):
            hex_string += f"{int(int_string[i:i+2]):x}"
        return hex_string

    def _hex_string_to_int_string(self: OWNSession, hex_string: str) -> str:
        int_string: str = ""
        for i in range(0, len(hex_string), 1):
            int_string += f"{int(hex_string[i:i+1], 16):0>2d}"
        return int_string



