#!/usr/bin/env python3
"""Edge case tests for LG TV MCP server."""

import json
import sys

from server import (
    tv_get_info, tv_list_apps, tv_get_volume, tv_set_volume,
    tv_notification, tv_mute, tv_get_current_app, tv_get_inputs,
    tv_get_current_channel, tv_channel_up, tv_channel_down,
    tv_play, tv_pause, tv_stop, tv_power_on, tv_launch_app,
)


def test(name, fn, check=None):
    print(f"\n{'='*60}")
    print(f"TEST: {name}")
    result = fn()
    print(f"Result: {str(result)[:300]}")
    # All tools must return str
    assert isinstance(result, str), f"FAIL: expected str, got {type(result).__name__}: {result!r}"
    if check:
        ok = check(result)
        print(f"→ {'PASS' if ok else 'FAIL'}")
        assert ok, f"Check failed: {name}"
    else:
        print("→ PASS (str returned, no crash)")
    return result


def main():
    print("=== LG TV MCP Edge Case Tests ===\n")

    # 1. All tools must return strings
    print("--- All tools return strings ---")
    test("tv_get_info returns str", tv_get_info,
         lambda r: isinstance(r, str) and len(r) > 10)

    test("tv_list_apps returns str (formatted)", tv_list_apps,
         lambda r: "→" in r)  # formatted as "App Name → app.id"

    test("tv_get_volume returns str", tv_get_volume,
         lambda r: r.isdigit() or '"error"' in r)

    test("tv_get_inputs returns str (formatted)", tv_get_inputs,
         lambda r: "→" in r or '"error"' in r)

    test("tv_get_current_app returns str", tv_get_current_app)
    test("tv_mute(True) returns str", lambda: tv_mute(True))
    test("tv_mute(False) returns str", lambda: tv_mute(False))

    # 2. tv_list_apps - verify parsed list (not sorted-string bug)
    apps_result = test(
        "tv_list_apps - at least 10 apps",
        tv_list_apps,
        lambda r: r.count("\n") >= 9,  # 10+ apps = 9+ newlines
    )

    # 3. tv_set_volume with boundary values
    orig_vol = tv_get_volume()
    test("tv_set_volume(0) - minimum", lambda: tv_set_volume(0))
    test("tv_set_volume(100) - maximum", lambda: tv_set_volume(100))
    # Restore
    try:
        vol = int(orig_vol)
        tv_set_volume(vol)
        print(f"\nVolume restored to {vol}")
    except (ValueError, TypeError):
        tv_set_volume(15)
        print("\nVolume restored to 15")

    # 4. tv_notification with special characters
    test("tv_notification with unicode/emoji", lambda: tv_notification("Test ⚡🎬 Edge Case"),
         lambda r: '"returnValue"' in r or '"error"' in r)

    # 5. tv_get_current_channel (may return error if not on live TV - that's ok)
    test("tv_get_current_channel returns str", tv_get_current_channel)

    # 6. tv_power_on - WOL (always works, just sends UDP)
    test("tv_power_on (WOL) returns str", tv_power_on,
         lambda r: "WOL" in r or "packet" in r.lower())

    # 7. tv_launch_app with invalid app id - should return error JSON, not crash
    test("tv_launch_app with bogus id returns str",
         lambda: tv_launch_app("com.nonexistent.app.xyz"),
         lambda r: isinstance(r, str))

    # 8. Verify error format when something fails is valid JSON with "error" key
    # We can't easily simulate TV off, but we can verify the error format is correct
    # by checking that the error handler in tv_call returns valid JSON
    from lgtv_client import tv_call
    # Simulate a failing coroutine
    async def failing_coro(client):
        raise RuntimeError("Simulated error")
    result = tv_call(failing_coro)
    try:
        data = json.loads(result)
        assert "error" in data, f"Error JSON missing 'error' key: {data}"
        print(f"\nSimulated error test → error JSON: {data}")
        print("→ PASS: error format is valid JSON with 'error' key")
    except json.JSONDecodeError:
        print(f"\nFAIL: tv_call error result is not valid JSON: {result!r}")
        sys.exit(1)

    print(f"\n{'='*60}")
    print("ALL EDGE CASE TESTS PASSED")
    print(f"{'='*60}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
