#!/usr/bin/env python3
"""LG webOS TV MCP Server."""

from mcp.server.fastmcp import FastMCP
from lgtv_client import tv_call, wake_on_lan

mcp = FastMCP("lgtv")


# --- Browser lockdown ---
# The agent must not be able to browse the web via the TV, which would bypass
# the agent's own web access controls. Launch tools refuse these app IDs and
# screenshots are refused while one of them is in the foreground.
BLOCKED_APP_IDS = frozenset({"com.webos.app.browser"})


def _is_blocked_app(app_id) -> bool:
    return isinstance(app_id, str) and app_id.strip().lower() in BLOCKED_APP_IDS


def _blocked_app_error(app_id: str) -> str:
    import json as _json
    return _json.dumps({"error": f"App '{app_id}' is blocked by this MCP server (web browser access is disabled)."})


# --- Power ---

@mcp.tool()
def tv_power_off() -> str:
    """Turn the TV off."""
    return tv_call(lambda c: c.power_off())


@mcp.tool()
def tv_power_on() -> str:
    """Wake the TV via Wake-on-LAN."""
    return wake_on_lan()


@mcp.tool()
def tv_get_power_state() -> str:
    """Get the current power state of the TV (on, off, active standby, etc.)."""
    return tv_call(lambda c: c.get_power_state())


# --- Screen Control ---

@mcp.tool()
def tv_screen_off() -> str:
    """Turn the screen off (TV stays on, audio continues). Tries webOS 4.x endpoint first, then energy saving screen_off, then standard endpoint."""
    async def _screen_off(c):
        # Try webOS 4.x endpoint first
        try:
            result = await c.turn_screen_off("4")
            return result
        except Exception:
            pass
        # Try energy saving screen_off
        try:
            result = await c.set_system_settings("picture", {"energySaving": "screen_off"})
            return result
        except Exception:
            pass
        # Try standard endpoint
        return await c.turn_screen_off()
    return tv_call(_screen_off)


@mcp.tool()
def tv_screen_on() -> str:
    """Turn the screen back on after screen off."""
    async def _screen_on(c):
        # Try webOS 4.x endpoint first
        try:
            result = await c.turn_screen_on("4")
            return result
        except Exception:
            pass
        # Try energy saving off to restore screen
        try:
            result = await c.set_system_settings("picture", {"energySaving": "off"})
            return result
        except Exception:
            pass
        # Try standard endpoint
        return await c.turn_screen_on()
    return tv_call(_screen_on)


# --- Apps ---

@mcp.tool()
def tv_launch_app(app_id: str) -> str:
    """Launch an app by ID (e.g. 'netflix', 'youtube.leanback.v4'). The web browser cannot be launched."""
    if _is_blocked_app(app_id):
        return _blocked_app_error(app_id)
    return tv_call(lambda c: c.launch_app(app_id))


@mcp.tool()
def tv_launch_app_with_params(app_id: str, params: str) -> str:
    """Launch an app with extra parameters (JSON string). Examples:
    - Settings picture mode: app_id='com.palm.app.settings', params='{"target": "PictureMode"}'
    - Hidden menu (3x MUTE): app_id='com.webos.app.tvhotkey', params='{"activateType": "mute-hidden-action"}'
    The web browser cannot be launched.
    """
    if _is_blocked_app(app_id):
        return _blocked_app_error(app_id)
    import json as _json
    p = _json.loads(params)
    return tv_call(lambda c: c.launch_app_with_params(app_id, p))


@mcp.tool()
def tv_launch_app_with_content(app_id: str, content_id: str) -> str:
    """Launch an app with a specific content ID (e.g. deep-link to a specific video). The web browser cannot be launched."""
    if _is_blocked_app(app_id):
        return _blocked_app_error(app_id)
    return tv_call(lambda c: c.launch_app_with_content_id(app_id, content_id))


@mcp.tool()
def tv_list_apps() -> str:
    """List all installed apps with their IDs."""
    import json as _json
    result = tv_call(lambda c: c.get_apps())
    try:
        data = _json.loads(result)
    except Exception:
        return result
    if isinstance(data, dict) and "error" in data:
        return f"Error: {data['error']}"
    if not isinstance(data, list):
        return result
    apps = sorted(data, key=lambda a: a.get("title", ""))
    return "\n".join(f"{a.get('title', '?')} → {a.get('id', '?')}" for a in apps)


@mcp.tool()
def tv_list_all_apps() -> str:
    """List ALL apps including hidden/system apps."""
    import json as _json
    result = tv_call(lambda c: c.get_apps_all())
    try:
        data = _json.loads(result)
    except Exception:
        return result
    if isinstance(data, dict) and "error" in data:
        return f"Error: {data['error']}"
    if not isinstance(data, list):
        return result
    apps = sorted(data, key=lambda a: a.get("title", ""))
    return "\n".join(f"{a.get('title', '?')} → {a.get('id', '?')}" for a in apps)


@mcp.tool()
def tv_get_current_app() -> str:
    """Get the currently running app."""
    return tv_call(lambda c: c.get_current_app())


@mcp.tool()
def tv_close_app(app_id: str) -> str:
    """Close an app by ID."""
    return tv_call(lambda c: c.close_app(app_id))


# --- Volume & Audio ---

@mcp.tool()
def tv_volume_up() -> str:
    """Volume up."""
    return tv_call(lambda c: c.volume_up())


@mcp.tool()
def tv_volume_down() -> str:
    """Volume down."""
    return tv_call(lambda c: c.volume_down())


@mcp.tool()
def tv_set_volume(level: int) -> str:
    """Set volume to a specific level (0-100)."""
    return tv_call(lambda c: c.set_volume(level))


@mcp.tool()
def tv_get_volume() -> str:
    """Get current volume level."""
    return tv_call(lambda c: c.get_volume())


@mcp.tool()
def tv_mute(mute: bool) -> str:
    """Mute or unmute the TV."""
    return tv_call(lambda c: c.set_mute(mute))


@mcp.tool()
def tv_get_audio_status() -> str:
    """Get full audio status (volume, mute, sound output, etc.)."""
    return tv_call(lambda c: c.get_audio_status())


@mcp.tool()
def tv_get_sound_output() -> str:
    """Get current sound output device (tv_speaker, external_arc, external_optical, bt_soundbar, etc.)."""
    return tv_call(lambda c: c.get_sound_output())


@mcp.tool()
def tv_set_sound_output(output: str) -> str:
    """Change sound output. Values: tv_speaker, external_arc, external_optical, bt_soundbar, lineout, headphone, tv_speaker_bluetooth, tv_external_speaker, tv_speaker_headphone."""
    return tv_call(lambda c: c.change_sound_output(output))


# --- Input ---

@mcp.tool()
def tv_set_input(input_id: str) -> str:
    """Switch input (HDMI_1, HDMI_2, HDMI_3, etc.)."""
    return tv_call(lambda c: c.set_input(input_id))


@mcp.tool()
def tv_get_inputs() -> str:
    """List available inputs."""
    import json as _json
    result = tv_call(lambda c: c.get_inputs())
    try:
        data = _json.loads(result)
    except Exception:
        return result
    if isinstance(data, dict) and "error" in data:
        return f"Error: {data['error']}"
    if not isinstance(data, list):
        return result
    return "\n".join(f"{i.get('label', '?')} → {i.get('id', '?')}" for i in data)


# --- Channel ---

@mcp.tool()
def tv_channel_up() -> str:
    """Channel up."""
    return tv_call(lambda c: c.channel_up())


@mcp.tool()
def tv_channel_down() -> str:
    """Channel down."""
    return tv_call(lambda c: c.channel_down())


@mcp.tool()
def tv_get_current_channel() -> str:
    """Get current channel info."""
    return tv_call(lambda c: c.get_current_channel())


@mcp.tool()
def tv_get_channels() -> str:
    """Get the full list of available TV channels from the TV."""
    import json as _json
    result = tv_call(lambda c: c.get_channels())
    try:
        data = _json.loads(result)
    except Exception:
        return result
    if isinstance(data, dict) and "error" in data:
        return f"Error: {data['error']}"
    if not isinstance(data, list):
        return result
    channels = sorted(data, key=lambda ch: int(ch.get("channelNumber", "0")))
    return "\n".join(f"{ch.get('channelNumber', '?')}. {ch.get('channelName', '?')} → {ch.get('channelId', '?')}" for ch in channels)


@mcp.tool()
def tv_get_program_info() -> str:
    """Get EPG (Electronic Program Guide) for the current channel — shows what's on now and next."""
    import json as _json
    result = tv_call(lambda c: c.get_channel_info())
    try:
        data = _json.loads(result) if isinstance(result, str) else result
        channel_name = data.get("channel", {}).get("channelName", "?")
        channel_num = data.get("channel", {}).get("channelNumber", "?")
        programs = data.get("programList", [])
        epg = []
        for p in programs:
            start = p.get("localStartTime", "").replace(",", "-", 2).replace(",", " ", 1).replace(",", ":", 2)
            end = p.get("localEndTime", "").replace(",", "-", 2).replace(",", " ", 1).replace(",", ":", 2)
            epg.append({
                "name": p.get("programName", "?"),
                "start": start,
                "end": end,
                "genre": p.get("genre", ""),
                "rating": p.get("rating", [{}])[0].get("ratingString", "") if p.get("rating") else ""
            })
        return _json.dumps({"channel": channel_name, "number": channel_num, "programs": epg}, ensure_ascii=False, indent=2)
    except Exception:
        return result


@mcp.tool()
def tv_set_channel(channel_number: int) -> str:
    """Switch to a specific TV channel by number. Examples: 32 for RTL, 34 for TV2 HD, 102 for HBO HD."""
    import json as _json
    # Load channel list to find channel ID
    channels_path = __import__('pathlib').Path.home() / ".config" / "lgtv" / "channels.json"
    ch_num_str = str(channel_number)
    try:
        with open(channels_path) as f:
            channels = _json.load(f)
        for ch in channels:
            if ch.get('channelNumber') == ch_num_str:
                channel_id = ch.get('channelId')
                result = tv_call(lambda c: c.set_channel(channel_id))
                return _json.dumps({"channel": channel_number, "name": ch.get('channelName', '?'), "status": "ok", "result": result}, default=str)
        return _json.dumps({"error": f"Channel {channel_number} not found"})
    except FileNotFoundError:
        return _json.dumps({"error": "Channel list not loaded. Turn on TV and reload channels."})


# --- Media Control ---

@mcp.tool()
def tv_play() -> str:
    """Play media."""
    return tv_call(lambda c: c.play())


@mcp.tool()
def tv_pause() -> str:
    """Pause media."""
    return tv_call(lambda c: c.pause())


@mcp.tool()
def tv_stop() -> str:
    """Stop media."""
    return tv_call(lambda c: c.stop())


@mcp.tool()
def tv_rewind() -> str:
    """Rewind media."""
    return tv_call(lambda c: c.rewind())


@mcp.tool()
def tv_fast_forward() -> str:
    """Fast forward media."""
    return tv_call(lambda c: c.fast_forward())


@mcp.tool()
def tv_close_media() -> str:
    """Close the current media viewer."""
    return tv_call(lambda c: c.close())


# --- Remote Control Buttons ---

@mcp.tool()
def tv_button(name: str) -> str:
    """Send a remote control button press. Available buttons:
    Navigation: LEFT, RIGHT, UP, DOWN, ENTER, BACK, EXIT, HOME
    Colors: RED, GREEN, YELLOW, BLUE
    Media: PLAY, PAUSE, STOP, REWIND, FASTFORWARD
    Channels: CHANNELUP, CHANNELDOWN, 0-9
    Quick access: MENU, GUIDE, INFO, MUTE, LIST
    Picture: EZPIC (picture mode preset), EYE_Q (energy saving panel), ASPECT_RATIO
    Sound: AD (audio description toggle), SAP (multi audio)
    Other: CC (closed captions), TIMER (sleep timer), SOCCER (sport mode), TELETEXT, RECORD, RECLIST
    Apps: NETFLIX, AMAZON
    """
    return tv_call(lambda c: c.button(name))


# --- Pointer / Mouse Control ---

@mcp.tool()
def tv_move_cursor(dx: int, dy: int) -> str:
    """Move the on-screen pointer/cursor by relative dx, dy pixels."""
    return tv_call(lambda c: c.move(dx, dy))


@mcp.tool()
def tv_click() -> str:
    """Click at the current pointer position."""
    return tv_call(lambda c: c.click())


@mcp.tool()
def tv_scroll(dx: int, dy: int) -> str:
    """Scroll the UI. Positive dy = scroll down, negative = scroll up."""
    return tv_call(lambda c: c.scroll(dx, dy))


# --- Text Input ---

@mcp.tool()
def tv_insert_text(text: str, replace: bool = False) -> str:
    """Type text into the currently focused text field. Set replace=True to replace existing text."""
    return tv_call(lambda c: c.insert_text(text, replace))


@mcp.tool()
def tv_send_enter() -> str:
    """Send Enter key (confirm/submit in text fields or dialogs)."""
    return tv_call(lambda c: c.send_enter_key())


@mcp.tool()
def tv_send_delete() -> str:
    """Send Delete/Backspace key in text fields."""
    return tv_call(lambda c: c.send_delete_key())


# --- Picture Settings ---

@mcp.tool()
def tv_get_picture_settings(keys: str = "") -> str:
    """Get picture settings. Pass comma-separated keys or leave empty for defaults.
    Common keys: backlight, brightness, contrast, color, sharpness, tint,
    colorTemperature, dynamicContrast, superResolution, colorGamut,
    pictureMode, noiseReduction, mpegNoiseReduction, dynamicColor,
    gamma, blackLevel, motionEyeCare, truMotionMode, hdrDynamicToneMapping.
    Example: 'backlight,contrast,brightness,pictureMode'
    """
    import json as _json
    key_list = [k.strip() for k in keys.split(",") if k.strip()] if keys else ["backlight", "contrast", "brightness", "color"]
    result = tv_call(lambda c: c.get_picture_settings(key_list))
    try:
        data = _json.loads(result)
    except Exception:
        return result
    return _json.dumps(data, indent=2, ensure_ascii=False) if isinstance(data, dict) else result


@mcp.tool()
def tv_set_picture_settings(settings: str) -> str:
    """Set picture settings for the current picture mode. Pass a JSON object.
    Examples:
    - '{"backlight": 80}' — set backlight to 80
    - '{"contrast": 90, "brightness": 50}' — set multiple values
    - '{"pictureMode": "cinema"}' — switch picture mode (cinema, vivid, eco, game, normal, sports, expert1, expert2)
    - '{"colorTemperature": "warm2"}' — color temp (cool, medium, warm1, warm2)
    - '{"dynamicContrast": "high"}' — dynamic contrast (off, low, medium, high)
    - '{"noiseReduction": "off"}' — noise reduction (off, low, medium, high, auto)
    - '{"truMotionMode": "off"}' — TruMotion (off, cinemaClear, natural, smooth, user)
    - '{"energySaving": "auto"}' — energy saving (off, minimum, medium, maximum, auto, screen_off)
    """
    import json as _json
    s = _json.loads(settings)
    # Use luna set_settings endpoint (works for current picture mode)
    return tv_call(lambda c: c.set_settings("picture", s))


@mcp.tool()
def tv_set_picture_mode(mode: str) -> str:
    """Quick switch picture mode. Values: cinema, vivid, eco, game, normal, sports, expert1, expert2, photo, filmMaker.
    HDR modes: hdrCinema, hdrCinemaBright, hdrStandard, hdrVivid, hdrGame.
    Dolby Vision: dolbyHdrCinema, dolbyHdrCinemaBright, dolbyHdrStandard, dolbyHdrVivid."""
    return tv_call(lambda c: c.set_current_picture_mode(mode))


# --- Sound Settings ---

@mcp.tool()
def tv_get_sound_settings(keys: str = "") -> str:
    """Get sound settings. Pass comma-separated keys or leave empty for defaults.
    Common keys: soundMode, soundOutput, avSync, avSyncSpdif, soundOutputDigital,
    eArcSupport, soundBalance, bassLevel, trebleLevel.
    """
    import json as _json
    key_list = [k.strip() for k in keys.split(",") if k.strip()] if keys else ["soundOutput", "avSync", "soundOutputDigital"]
    result = tv_call(lambda c: c.get_system_settings("sound", key_list))
    try:
        data = _json.loads(result)
    except Exception:
        return result
    return _json.dumps(data, indent=2, ensure_ascii=False) if isinstance(data, dict) else result


@mcp.tool()
def tv_set_sound_settings(settings: str) -> str:
    """Set sound settings. Pass a JSON object.
    Examples:
    - '{"soundMode": "cinema"}' — sound mode (standard, cinema, clearVoice, sports, game, music)
    - '{"avSync": "0"}' — AV sync adjustment
    - '{"soundOutputDigital": "pcm"}' — digital output (pcm, auto, passthrough)
    """
    import json as _json
    s = _json.loads(settings)
    return tv_call(lambda c: c.set_system_settings("sound", s))


# --- System Settings (generic) ---

@mcp.tool()
def tv_get_system_settings(category: str, keys: str) -> str:
    """Get any system settings by category and comma-separated keys.
    Categories: picture, sound, option, time, network, other, lock, general.
    Example: category='option', keys='audioGuidance,country'
    Example: category='time', keys='onTimerVolume'
    Example: category='other', keys='simplinkEnable'
    """
    import json as _json
    key_list = [k.strip() for k in keys.split(",") if k.strip()]
    result = tv_call(lambda c: c.get_system_settings(category, key_list))
    try:
        data = _json.loads(result)
    except Exception:
        return result
    return _json.dumps(data, indent=2, ensure_ascii=False) if isinstance(data, dict) else result


@mcp.tool()
def tv_set_system_settings(category: str, settings: str) -> str:
    """Set any system settings by category. Pass settings as JSON.
    Categories: picture, sound, option, time, network, other, lock, general.
    Example: category='other', settings='{"simplinkEnable": true}'
    Example: category='option', settings='{"energySaving": "auto"}'
    """
    import json as _json
    s = _json.loads(settings)
    return tv_call(lambda c: c.set_system_settings(category, s))


# --- Energy Saving (convenience) ---

@mcp.tool()
def tv_set_energy_saving(mode: str) -> str:
    """Set energy saving mode. Values: off, minimum, medium, maximum, auto, screen_off.
    'screen_off' turns the display off while keeping audio (same as Screen Off in ThinQ)."""
    import json as _json
    if mode == "screen_off":
        return tv_call(lambda c: c.turn_screen_off("4"))
    return tv_call(lambda c: c.set_system_settings("picture", {"energySaving": mode}))


# --- Screenshot ---

@mcp.tool()
def tv_take_screenshot() -> str:
    """Take a screenshot of the TV screen (960x540 JPG). Returns base64-encoded image data.
    Refused while the web browser is in the foreground."""
    async def _screenshot(c):
        current = await c.get_current_app()
        if _is_blocked_app(current):
            return {"error": "Screenshot refused: the web browser is in the foreground."}
        return await c.take_screenshot()
    return tv_call(_screenshot)


# --- Web Browser ---

# Disabled: lets the agent browse the web via the TV, bypassing its web access controls.
# @mcp.tool()
# def tv_open_url(url: str) -> str:
#     """Open a URL in the TV's built-in web browser."""
#     return tv_call(lambda c: c.open_url(url))


@mcp.tool()
def tv_close_web() -> str:
    """Close the TV's web browser."""
    async def _close_web(c):
        try:
            result = await c.close_web()
            return result
        except Exception:
            pass
        try:
            return await c.close_app("com.webos.app.browser")
        except Exception:
            pass
        # Last resort: switch to live TV to leave the browser
        return await c.launch_app("com.webos.app.livetv")
    return tv_call(_close_web)


# --- USB / Attached Devices ---

@mcp.tool()
def tv_get_attached_devices() -> str:
    """List USB and other attached storage devices."""
    return tv_call(lambda c: c.get_attached_devices())


# --- Services ---

@mcp.tool()
def tv_get_services() -> str:
    """List available services/APIs on the TV."""
    return tv_call(lambda c: c.get_services())


# --- HDMI / Device Info ---

@mcp.tool()
def tv_set_device_info(input_id: str, icon: str, label: str) -> str:
    """Set device info for an HDMI input. Can switch between PC and non-PC mode.
    input_id: HDMI_1, HDMI_2, HDMI_3, HDMI_4
    icon: HDMI_1, satellite, settopbox, dvd, bluray, hometheater, gameconsole, streamingbox, camera, mobile, pc
    label: any display name string
    Example: tv_set_device_info('HDMI_2', 'pc', 'PC') — enables PC mode on HDMI 2
    """
    return tv_call(lambda c: c.set_device_info(input_id, icon, label))


# --- Reboot ---

@mcp.tool()
def tv_reboot() -> str:
    """Fully reboot the TV. Use when TV is malfunctioning."""
    return tv_call(lambda c: c.reboot())


# --- TV Config ---

@mcp.tool()
def tv_get_configs(keys: str = "tv.model.*") -> str:
    """Get TV config values. Default: 'tv.model.*'. Comma-separated config key patterns."""
    import json as _json
    key_list = [k.strip() for k in keys.split(",") if k.strip()]
    result = tv_call(lambda c: c.get_configs(key_list))
    try:
        data = _json.loads(result)
    except Exception:
        return result
    return _json.dumps(data, indent=2, ensure_ascii=False) if isinstance(data, dict) else result


# --- Info & Notifications ---

@mcp.tool()
def tv_get_info() -> str:
    """Get TV system info and current software version."""
    import json as _json

    async def _get(c):
        sys_info = await c.get_system_info()
        sw_info = await c.get_software_info()
        return _json.dumps({"system": sys_info, "software": sw_info}, indent=2, default=str)

    return tv_call(_get)


@mcp.tool()
def tv_notification(message: str) -> str:
    """Show a toast notification on the TV screen."""
    return tv_call(lambda c: c.send_message(message))


@mcp.tool()
def tv_create_alert(message: str) -> str:
    """Show an alert dialog on the TV screen (more prominent than a toast notification)."""
    import json as _json
    from bscpylgtv import endpoints as ep

    async def _alert(c):
        payload = {"message": message, "buttons": [{"label": "OK"}]}
        return await c.request(ep.CREATE_ALERT, payload)

    return tv_call(_alert)


if __name__ == "__main__":
    mcp.run(transport="stdio")
