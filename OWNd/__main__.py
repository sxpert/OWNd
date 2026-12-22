""" OWNd entry point when running it directly from CLI
(as opposed to imported into another project)
"""
from __future__ import annotations

import argparse
import asyncio
from logging import (
    Formatter,
    Logger, 
    StreamHandler, 
    getLogger, 
    DEBUG, 
    INFO, 
    WARNING )

from .message.own_message_factory import message_factory

from .own_gateway import OWNGateway
from .own_event_session import OWNEventSession
from .own_session import SessionError

class DummyLogger (Logger):
    def __init__(self: DummyLogger, name: str = '', level: int = 0) -> None:
        pass
    def info(self: DummyLogger, msg: object, *args: object, **kwargs: object) -> None:
        pass
    def debug(self: DummyLogger, msg: object, *args: object, **kwargs: object) -> None:
        pass


async def main(arguments: dict[str, str | int | Logger ], connection: OWNEventSession) -> None:
    """Package entry point!"""

    address = (
        arguments["address"]
        if "address" in arguments and isinstance(arguments["address"], str)
        else None
    )
    port = (
        arguments["port"]
        if "port" in arguments and isinstance(arguments["port"], int)
        else None
    )
    if address is not None and port is None:
        port = 20000
    password = (
        arguments["password"]
        if "password" in arguments and isinstance(arguments["password"], str)
        else None
    )
    serial_number = (
        arguments["serialNumber"]
        if "serialNumber" in arguments and isinstance(arguments["serialNumber"], str)
        else None
    )
    logger: Logger = (
        arguments["logger"]
        if "logger" in arguments and isinstance(arguments["logger"], Logger)
        else DummyLogger()
    )

    logger.info("Starting discovery of a supported gateway via SSDP")
    gateway = await OWNGateway.build_from_discovery_info(
        {
            "address": address,
            "port": port,
            "password": password,
            "serialNumber": serial_number,
        }
    )
    connection.gateway = gateway

    connection.logger = logger

    logger.info("Starting connection to the discovered gateway")
    await connection.connect()

    logger.info("Now waiting for events from the gateway (e.g. a cover opening/closing)")
    while True:
        try:
            msg_str: str = await connection.get_next()
        except SessionError:
            logger.exception("Event session stopped")
            raise
        except Exception as e:
            logger.exception(e)
            continue

        try:
            message = message_factory(msg_str)
        except Exception as e:
            logger.exception(e)
            continue
        
        # logger.debug(f"main: recv < {message.__class__.__name__} {message} >")

        if message is None:
            continue

        try:
            from .message.own_event.own_event import OWNEvent
            if  isinstance(message, OWNEvent) and message.is_event:
                logger.info(f"{message.human_readable_log}")
            else:
                logger.info(f"{message.__class__.__name__}({message})")
        except Exception as e:
            logger.exception(e)

if __name__ == "__main__":

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "-a", "--address", type=str, help="IP address of the OpenWebNet gateway"
    )
    parser.add_argument(
        "-p",
        "--port",
        type=int,
        help="TCP port to connectect the gateway, default is 20000",
    )
    parser.add_argument(
        "-P",
        "--password",
        type=str,
        help="Numeric password for the OpenWebNet connection, default is 12345",
    )
    parser.add_argument(
        "-m",
        "--mac",
        type=str,
        help="MAC address of the gateway (to be used as ID, if  not found via SSDP)",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        type=int,
        help="Change output verbosity [0 = WARNING; 1 = INFO (default); 2 = DEBUG]",
    )
    args = parser.parse_args()

    # create logger with 'OWNd'
    _logger = getLogger("OWNd")
    _logger.setLevel(DEBUG)

    # create console handler which logs even debug messages
    log_stream_handler = StreamHandler()

    # set debug level
    _level: int = INFO
    _lines: str = ""

    if args.verbose is not None:
        if args.verbose == 0:
            _level = WARNING
        if args.verbose >= 2:
            _level = DEBUG
        # add the lines to the debug message
        if args.verbose >= 3:
            _lines = "- %(filename)s:%(lineno)d "
    log_stream_handler.setLevel(_level)

    # create formatter and add it to the handlers
    formatter = Formatter(
        f"%(asctime)s - %(name)s - %(levelname)s {_lines}- %(message)s"
    )
    log_stream_handler.setFormatter(formatter)
    # add the handlers to the logger
    _logger.addHandler(log_stream_handler)

    # event_session = OWNEventSession(gateway=None, logger=_logger)
    event_session = OWNEventSession(logger=_logger)
    
    _arguments: dict[str, str | int | Logger ] = {
        "address": args.address,
        "port": args.port,
        "password": args.password,
        "serialNumber": args.mac,
        "logger": _logger,
    }

    # try both for newer versions of python
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        _logger.critical(f"creating new event loop")
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    main_task = asyncio.ensure_future(main(_arguments, event_session))
    # loop.set_debug(True)

    try:
        _logger.info("Starting OWNd.")
        loop.run_forever()
        # asyncio.run(main(arguments))
    except KeyboardInterrupt:
        _logger.info("Stoping OWNd.")
        main_task.cancel()
        loop.run_until_complete(event_session.close())
        loop.stop()
        loop.close()
    finally:
        _logger.info("OWNd stopped.")
