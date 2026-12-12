""" This module handles TCP connections to the OpenWebNet gateway """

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


class OWNSession:
    """Connection to OpenWebNet gateway"""

    SEPARATOR = "##".encode()

    # annotations for stream reader/writer:
    _stream_reader: asyncio.StreamReader | None
    _stream_writer: asyncio.StreamWriter | None

    _gateway: OWNGateway | None

    # def __init__(self: OWNSession, 
    #              gateway: OWNGateway,
    #              connection_type: str = "test",
    #              logger: logging.Logger | None = None) -> None:
    def __init__(self: OWNSession, 
                 connection_type: str = "test",
                 logger: logging.Logger | None = None) -> None:
        """Initialize the class
        Arguments:
        gateway: OpenWebNet gateway instance
        connection_type: used when logging to identify this session - defaults to 'test'
        logger: instance of logging - one will be provided if missing
        """
        
        self._gateway = None

        self._type = connection_type.lower()
        if logger is not None:
            self._logger = logger
        else:
            # obtain a default logger
            self._logger = logging.getLogger(__name__)
            self._logger.critical(f"using default logger")


        # init them to None:
        self._stream_reader = None
        self._stream_writer = None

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
        return self._gateway.log_id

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
        retry_count = 0
        retry_timer = 1

        while True:
            try:
                if retry_count > 2:
                    self._logger.error(f"{self._gateway.log_id} Test session connection still refused after 3 attempts.")
                    return None
                (self._stream_reader, self._stream_writer,) = (
                    await asyncio.open_connection(self._gateway.address, self._gateway.port)
                )
                break
            except ConnectionRefusedError:
                self._logger.warning(f"{self._gateway.log_id} Test session connection refused, retrying in {retry_timer}s.")
                await asyncio.sleep(retry_timer)
                retry_count += 1
                retry_timer *= 2

        try:
            result = await self._negotiate()
            await self.close()
        except ConnectionResetError:
            error = True
            error_message = "password_retry"
            self._logger.error(f"{self._gateway.log_id} Negotiation reset while opening {self._type} session. Wait 60 seconds before retrying.")

            return {"Success": not error, "Message": error_message}

        return result

    #==============================================================================================
    #
    #
    #
    #==============================================================================================

    async def connect(self) -> dict[str, bool | str | None] | None:
        self._logger.debug("%s Opening %s session.", self._gateway.log_id, self._type)

        retry_count = 0
        retry_timer = 1

        while True:
            try:
                if retry_count > 4:
                    self._logger.error(
                        "%s %s session connection still refused after 5 attempts.",
                        self._gateway.log_id,
                        self._type.capitalize(),
                    )
                    return None
                self._logger.critical(f"attempting connection")
                (
                    self._stream_reader,
                    self._stream_writer,
                ) = await asyncio.open_connection(
                    self._gateway.address, self._gateway.port
                )
                _success =  await self._negotiate()
                return _success 
            except (ConnectionRefusedError, asyncio.IncompleteReadError):
                self._logger.warning(
                    "%s %s session connection refused, retrying in %ss.",
                    self._gateway.log_id,
                    self._type.capitalize(),
                    retry_timer,
                )
                await asyncio.sleep(retry_timer)
                retry_count += 1
                retry_timer = retry_count * 2
            except ConnectionResetError:
                self._logger.warning(
                    "%s %s session connection reset, retrying in 60s.",
                    self._gateway.log_id,
                    self._type.capitalize(),
                )
                await asyncio.sleep(60)
                retry_count += 1
            except Exception as e:
                self._logger.error(f"UNTRAPPED EXCEPTION")
                self._logger.exception(e)
                await asyncio.sleep(0)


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
        self._logger.error(f"Unable to send {raw_data}, no self._stream_writer")
        await asyncio.sleep(0)
        return -1

    async def _recv(self: OWNSession) -> str:
        if self._stream_reader:
            raw_data: bytes = await self._stream_reader.readuntil(OWNSession.SEPARATOR)
            self._logger.debug(f"< {raw_data}")
            return raw_data.decode()
        
        self._logger.error(f"Unable to receive data, no self._stream_reader")
        await asyncio.sleep(0)
        return ''


    async def close(self: OWNSession) -> None:
        """Closes the connection to the OpenWebNet gateway"""

        # this method may be invoked on an empty instance of OWNSession, so be robust against Nones:
        if self._stream_writer is not None:
            self._stream_writer.close()
            await self._stream_writer.wait_closed()
        try:
            if self._logger:

                if self._gateway:
                    self._logger.debug(f"{self._gateway.log_id} - {self._type.capitalize()} session closed.")
                else:
                    self._logger.debug(f"{self._type.capitalize()} - there was no gateway to close")
        except Exception as e:
            # don't care about not being able to display the debug message
            self._logger.exception(e)

    #==============================================================================================
    #
    #
    #
    #==============================================================================================

    async def _negotiate(self: OWNSession) -> dict[str, bool | str | None]:
        self._logger.critical("start of the negociation process")

        type_id = 0 if self._type == "command" else 1
        error = False
        error_message = None

        self._logger.debug(
            "%s Negotiating %s session.", self._gateway.log_id, self._type
        )

        await self._send(f"*99*{type_id}##")

        msg_str: str = await self._recv()
        resulting_message = message_factory(msg_str)
        if isinstance(resulting_message, OWNSignaling):
            # self._logger.debug("%s Reply: `%s`", self._gateway.log_id, resulting_message)


            if resulting_message.is_nack():
                self._logger.error(
                    "%s Error while opening %s session.", self._gateway.log_id, self._type
                )
                error = True
                error_message = "connection_refused"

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
                                self._logger.error("")
                        except asyncio.IncompleteReadError:
                            error = True
                            error_message = "password_error"
                            self._logger.error(
                                "%s Password error while opening %s session.",
                                self._gateway.log_id,
                                self._type,
                            )
                        except asyncio.TimeoutError:
                            error = True
                            error_message = "password_error"
                            self._logger.error(
                                "%s Password timeout error while opening %s session.",
                                self._gateway.log_id,
                                self._type,
                            )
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
                        self._logger.error(f"got {resulting_message.__class__.__name__} instead of the expected OWNSignaling")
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



