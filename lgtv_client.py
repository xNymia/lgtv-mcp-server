"""LG webOS TV client wrapper — handles connection lifecycle."""

import asyncio
import json
import struct
import socket
from pathlib import Path

from bscpylgtv import WebOsClient


def load_config():
    """Load TV connection settings from ~/.config/lgtv/config.json."""
    config_path = Path.home() / ".config" / "lgtv" / "config.json"
    if not config_path.exists():
        raise FileNotFoundError(
            f"Missing config file: {config_path}. Copy config.example.json and fill in your TV details."
        )
    with open(config_path) as f:
        return json.load(f)


CONFIG = load_config()
HOST = CONFIG["host"]
CLIENT_KEY = CONFIG["client_key"]
MAC = CONFIG["mac"]
BROADCAST_ADDR = CONFIG.get("broadcast", "255.255.255.255")


async def _run(coro_factory, connect_timeout=10):
    """Connect, run a coroutine against the client, disconnect."""
    client = await WebOsClient.create(HOST, client_key=CLIENT_KEY, ping_interval=None, ping_timeout=None)
    await asyncio.wait_for(client.connect(), timeout=connect_timeout)
    try:
        return await coro_factory(client)
    finally:
        try:
            await client.disconnect()
        except Exception:
            pass


def tv_call(coro_factory):
    """Sync wrapper: connect → run → disconnect. Always returns a string."""
    import json as _json
    import concurrent.futures
    try:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            # Already inside an event loop (e.g. FastMCP context) — run in a thread
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                fut = pool.submit(asyncio.run, _run(coro_factory))
                try:
                    result = fut.result(timeout=15)
                except concurrent.futures.TimeoutError:
                    return _json.dumps({"error": "TV command timed out (15s). Is the TV on?"})
        else:
            result = asyncio.run(_run(coro_factory))

        if isinstance(result, str):
            return result
        return _json.dumps(result, default=str)
    except Exception as e:
        return _json.dumps({"error": str(e)})


def wake_on_lan():
    """Send WOL magic packet + WebSocket wake to turn TV on."""
    import ssl as _ssl
    import time as _time

    # Step 1: WOL packets
    mac_bytes = bytes.fromhex(MAC.replace(":", ""))
    magic = b"\xff" * 6 + mac_bytes * 16
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for _ in range(5):
            s.sendto(magic, ("255.255.255.255", 9))
            if BROADCAST_ADDR != "255.255.255.255":
                s.sendto(magic, (BROADCAST_ADDR, 9))
            s.sendto(magic, (HOST, 9))
            _time.sleep(0.3)

    # Step 2: WebSocket wake (LG TVs respond to this in standby)
    try:
        async def _ws_wake():
            import websockets
            ctx = _ssl.SSLContext(_ssl.PROTOCOL_TLS_CLIENT)
            ctx.check_hostname = False
            ctx.verify_mode = _ssl.CERT_NONE
            ws = await asyncio.wait_for(
                websockets.connect(f"wss://{HOST}:3001", ssl=ctx),
                timeout=5
            )
            reg = {"type": "register", "payload": {"client-key": CLIENT_KEY}}
            await ws.send(__import__('json').dumps(reg))
            await ws.close()

        asyncio.run(_ws_wake())
    except Exception:
        pass  # WebSocket wake is best-effort

    return "WOL + WebSocket wake sent"
