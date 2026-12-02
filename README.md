# LG webOS TV MCP Server

A Python MCP server for controlling LG webOS TVs from MCP-compatible assistants.

It exposes tools for power, apps, volume/audio, inputs, channels, media controls, pointer/text input, picture/sound settings, browser control, screenshots, notifications, and more.

## Features

- Wake via Wake-on-LAN plus best-effort webOS websocket wake
- Power off / power state
- Launch and close apps
- Volume, mute, sound output, audio status
- HDMI/input switching
- Channel up/down and channel selection from a local channel cache
- Remote button presses, pointer movement, click, scroll
- Text input and enter/delete keys
- Picture, sound, energy saving, and system settings
- Browser URL open/close
- TV screenshots and notifications

## Fork adjustments

This fork changes the upstream behaviour in the following ways.

### Web browser lockdown

The TV is a separate device on your network, so an agent driving its browser would bypass the agent's own web access controls. To prevent that:

- `tv_open_url` is disabled (commented out in `server.py`). `tv_close_web` is kept.
- `tv_launch_app`, `tv_launch_app_with_params` and `tv_launch_app_with_content` refuse app IDs in `BLOCKED_APP_IDS` (`com.webos.app.browser`) and return an error without contacting the TV.
- `tv_take_screenshot` refuses while a blocked app is in the foreground.

This is not a complete control: the browser may still be reachable through on-screen menus with the remote, pointer and text tools, or through apps with their own web views. For a hard guarantee, restrict the TV's internet access at your router or DNS.

## Requirements

- Python 3.10+
- An LG webOS TV on the same network
- TV pairing/client key from `bscpylgtv`

Install dependencies:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

## Configuration

Create `~/.config/lgtv/config.json`:

```bash
mkdir -p ~/.config/lgtv
cp config.example.json ~/.config/lgtv/config.json
```

Then edit the values:

```json
{
  "host": "192.168.1.123",
  "client_key": "your-lg-webos-client-key",
  "mac": "AA:BB:CC:DD:EE:FF",
  "broadcast": "192.168.1.255"
}
```

Notes:

- `host`: TV IP address or hostname.
- `client_key`: the webOS pairing key. Keep this private.
- `mac`: TV MAC address, used for Wake-on-LAN.
- `broadcast`: optional LAN broadcast address for Wake-on-LAN. Defaults to `255.255.255.255`.

## MCP setup

Example MCP server config:

```json
{
  "mcpServers": {
    "lgtv": {
      "command": "python3",
      "args": ["/absolute/path/to/lgtv-mcp-server/server.py"]
    }
  }
}
```

If you use a virtual environment, point `command` to `.venv/bin/python`.

## Run manually

```bash
python3 server.py
```

The server uses stdio transport.

## Security

Do not commit your real `~/.config/lgtv/config.json`. It contains your TV address, MAC address, and pairing client key.

This repository only includes `config.example.json` with placeholder values.

## License

MIT
