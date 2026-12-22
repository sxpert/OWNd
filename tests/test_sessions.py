"""Tests for connection, event and command session lifecycle."""

import asyncio
from contextlib import asynccontextmanager

import pytest

from OWNd.own_command_session import (
    CommandDeliveryUncertainError,
    CommandRejectedError,
    OWNCommandSession,
)
from OWNd.own_event_session import OWNEventSession
from OWNd.own_gateway import OWNGateway
from OWNd.own_session import (
    SessionAuthenticationError,
    SessionClosedError,
    SessionConnectionError,
    SessionNegotiationError,
)
from OWNd.message.own_command.own_command import OWNCommand


@asynccontextmanager
async def gateway_server(handler):
    tasks = set()
    writers = set()

    async def client(reader, writer):
        tasks.add(asyncio.current_task())
        writers.add(writer)
        try:
            await handler(reader, writer)
        finally:
            writer.close()
            await writer.wait_closed()
            writers.discard(writer)

    server = await asyncio.start_server(client, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    try:
        yield OWNGateway({"address": "127.0.0.1", "port": port})
    finally:
        server.close()
        await server.wait_closed()
        for writer in list(writers):
            writer.close()
        if tasks:
            await asyncio.sleep(0)
            for task in tasks:
                if not task.done():
                    task.cancel()
            results = await asyncio.gather(*tasks, return_exceptions=True)
            for result in results:
                if isinstance(result, Exception):
                    raise result


async def negotiate(reader, writer, session_type):
    assert await reader.readuntil(b"##") == f"*99*{session_type}##".encode()
    writer.write(b"*#*1##*#*1##")
    await writer.drain()


def test_event_reconnects_after_eof_and_stays_connected_when_idle():
    async def run():
        connections = 0
        first_connected = asyncio.Event()
        drop = asyncio.Event()

        async def handler(reader, writer):
            nonlocal connections
            connections += 1
            await negotiate(reader, writer, 1)
            if connections == 1:
                first_connected.set()
                await drop.wait()
            else:
                writer.write(b"*1*1*12##")
                await writer.drain()
                await reader.read()

        async with gateway_server(handler) as gateway:
            session = OWNEventSession()
            session.gateway = gateway
            session.BACKOFF_INITIAL = 0.01
            await session.connect()
            await first_connected.wait()
            task = asyncio.create_task(session.get_next())
            await asyncio.sleep(0.05)
            assert not task.done()
            assert connections == 1
            drop.set()
            assert await asyncio.wait_for(task, 1) == "*1*1*12##"
            assert connections == 2
            await session.close()

    asyncio.run(run())


@pytest.mark.parametrize(
    ("frames", "exception"),
    [
        (b"*#*0##", SessionNegotiationError),
        (b"*#*1##*1*1*12##", SessionNegotiationError),
        (b"*#*1##*#123##", SessionAuthenticationError),
    ],
)
def test_failed_negotiation_is_not_connected_and_closes_stream(frames, exception):
    async def run():
        disconnected = asyncio.Event()

        async def handler(reader, writer):
            await reader.readuntil(b"##")
            writer.write(frames)
            await writer.drain()
            await reader.read()
            disconnected.set()

        async with gateway_server(handler) as gateway:
            session = OWNEventSession()
            session.gateway = gateway
            with pytest.raises(exception):
                await session.connect()
            assert not session._connected
            assert session._stream_writer is None
            await asyncio.wait_for(disconnected.wait(), 1)

    asyncio.run(run())


def test_command_ack_loss_is_not_replayed_and_next_command_reconnects():
    async def run():
        commands = []

        async def handler(reader, writer):
            await negotiate(reader, writer, 0)
            commands.append(await reader.readuntil(b"##"))
            if len(commands) == 1:
                return
            writer.write(b"*#*1##")
            await writer.drain()
            await reader.read()

        async with gateway_server(handler) as gateway:
            session = OWNCommandSession()
            session.gateway = gateway
            await session.connect()
            with pytest.raises(CommandDeliveryUncertainError):
                await session.send("*1*1*12##")
            await session.send("*1*0*12##")
            assert commands == [b"*1*1*12##", b"*1*0*12##"]
            await session.close()

    asyncio.run(run())


def test_command_nack_is_reported_without_replaying():
    async def run():
        commands = []

        async def handler(reader, writer):
            await negotiate(reader, writer, 0)
            commands.append(await reader.readuntil(b"##"))
            writer.write(b"*#*0##")
            await writer.drain()
            await reader.read()

        async with gateway_server(handler) as gateway:
            session = OWNCommandSession()
            session.gateway = gateway
            await session.connect()
            with pytest.raises(CommandRejectedError):
                await session.send("*1*1*12##")
            await session.close()
            assert commands == [b"*1*1*12##"]

    asyncio.run(run())


def test_command_ignores_data_frame_before_ack():
    async def run():
        async def handler(reader, writer):
            await negotiate(reader, writer, 0)
            await reader.readuntil(b"##")
            writer.write(b"*#13**15*200##*#*1##")
            await writer.drain()
            await reader.read()

        async with gateway_server(handler) as gateway:
            session = OWNCommandSession()
            session.gateway = gateway
            await session.connect()
            await session.send(OWNCommand("*1*1*12##"), is_status_request=True)
            await session.close()

    asyncio.run(run())


def test_command_timeout_closes_session_without_replay():
    async def run():
        commands = []

        async def handler(reader, writer):
            await negotiate(reader, writer, 0)
            commands.append(await reader.readuntil(b"##"))
            await reader.read()

        async with gateway_server(handler) as gateway:
            session = OWNCommandSession()
            session.gateway = gateway
            session.RESPONSE_TIMEOUT = 0.05
            await session.connect()
            with pytest.raises(CommandDeliveryUncertainError):
                await session.send("*1*1*12##")
            assert commands == [b"*1*1*12##"]
            assert session._stream_writer is None
            await session.close()

    asyncio.run(run())


def test_command_rejects_non_message_input():
    async def run():
        session = OWNCommandSession()
        with pytest.raises(TypeError):
            await session.send(42)

    asyncio.run(run())


def test_cancelled_event_read_closes_connection():
    async def run():
        disconnected = asyncio.Event()

        async def handler(reader, writer):
            await negotiate(reader, writer, 1)
            await reader.read()
            disconnected.set()

        async with gateway_server(handler) as gateway:
            session = OWNEventSession()
            session.gateway = gateway
            await session.connect()
            task = asyncio.create_task(session.get_next())
            await asyncio.sleep(0)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            await asyncio.wait_for(disconnected.wait(), 1)
            assert session._stream_writer is None
            await session.close()

    asyncio.run(run())


def test_close_interrupts_retry_backoff():
    async def run():
        session = OWNEventSession()
        session.gateway = OWNGateway({"address": "127.0.0.1", "port": 1})
        session.BACKOFF_INITIAL = 30
        task = asyncio.create_task(session.get_next())
        await asyncio.sleep(0.05)
        await session.close()
        with pytest.raises(SessionClosedError):
            await asyncio.wait_for(task, 1)

    asyncio.run(run())


def test_connect_timeout_closes_stream_and_reports_failure():
    async def run():
        disconnected = asyncio.Event()

        async def handler(reader, writer):
            await reader.readuntil(b"##")
            await reader.read()
            disconnected.set()

        async with gateway_server(handler) as gateway:
            session = OWNEventSession()
            session.gateway = gateway
            session.RETRY_LIMIT = 1
            session.NEGOTIATION_TIMEOUT = 0.05
            with pytest.raises(SessionConnectionError):
                await session.connect()
            await asyncio.wait_for(disconnected.wait(), 1)
            assert session._stream_writer is None

    asyncio.run(run())


def test_close_interrupts_negotiation():
    async def run():
        started = asyncio.Event()

        async def handler(reader, writer):
            await reader.readuntil(b"##")
            started.set()
            await reader.read()

        async with gateway_server(handler) as gateway:
            session = OWNEventSession()
            session.gateway = gateway
            task = asyncio.create_task(session.connect())
            await asyncio.wait_for(started.wait(), 1)
            await session.close()
            with pytest.raises(SessionClosedError):
                await asyncio.wait_for(task, 1)

    asyncio.run(run())


def test_event_retries_an_initial_outage():
    async def run():
        session = OWNEventSession()
        session.RETRY_LIMIT = 1
        session.BACKOFF_INITIAL = 0.01
        attempts = 0

        async def handler(reader, writer):
            await negotiate(reader, writer, 1)
            writer.write(b"*1*1*12##")
            await writer.drain()
            await reader.read()

        async with gateway_server(handler) as gateway:
            session.gateway = gateway
            real_connect = asyncio.open_connection

            async def fail_once(*args, **kwargs):
                nonlocal attempts
                attempts += 1
                if attempts == 1:
                    raise ConnectionRefusedError("temporary")
                return await real_connect(*args, **kwargs)

            from unittest.mock import patch
            with patch("OWNd.own_session.asyncio.open_connection", fail_once):
                assert await asyncio.wait_for(session.get_next(), 1) == "*1*1*12##"
            assert attempts == 2
            await session.close()

    asyncio.run(run())


def test_rapid_disconnects_back_off():
    async def run():
        connections = 0

        async def handler(reader, writer):
            nonlocal connections
            connections += 1
            await negotiate(reader, writer, 1)

        async with gateway_server(handler) as gateway:
            session = OWNEventSession()
            session.gateway = gateway
            session.BACKOFF_INITIAL = 0.1
            task = asyncio.create_task(session.get_next())
            await asyncio.sleep(0.05)
            assert connections == 1
            await session.close()
            with pytest.raises(SessionClosedError):
                await asyncio.wait_for(task, 1)

    asyncio.run(run())


def test_cancelling_command_discards_connection():
    async def run():
        received = asyncio.Event()
        disconnected = asyncio.Event()

        async def handler(reader, writer):
            await negotiate(reader, writer, 0)
            await reader.readuntil(b"##")
            received.set()
            await reader.read()
            disconnected.set()

        async with gateway_server(handler) as gateway:
            session = OWNCommandSession()
            session.gateway = gateway
            await session.connect()
            task = asyncio.create_task(session.send("*1*1*12##"))
            await asyncio.wait_for(received.wait(), 1)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            await asyncio.wait_for(disconnected.wait(), 1)
            assert session._stream_writer is None
            await session.close()

    asyncio.run(run())
