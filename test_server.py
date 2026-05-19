#!/usr/bin/env python3
"""Test LG TV MCP tools against the real TV."""

import sys
import json

from server import (
    tv_get_info, tv_list_apps, tv_get_volume, tv_set_volume,
    tv_notification, tv_mute, tv_get_current_app, tv_get_inputs,
)


def test(name, fn, check=None):
    print(f"\n{'='*60}")
    print(f"TEST: {name}")
    print(f"{'='*60}")
    result = fn()
    print(result)
    if check:
        ok = check(result)
        print(f"→ {'PASS' if ok else 'FAIL'}")
        return ok
    print("→ PASS (no crash)")
    return True


def main():
    results = []

    results.append(test(
        "tv_get_info",
        tv_get_info,
        lambda r: "product_name" in r.lower() or "model" in r.lower() or "firmware" in r.lower() or "webos" in r.lower(),
    ))

    results.append(test(
        "tv_list_apps",
        tv_list_apps,
        lambda r: r.count("\n") >= 15,  # 16+ apps
    ))

    results.append(test(
        "tv_get_volume",
        tv_get_volume,
    ))

    # Save current volume, change it, restore
    orig = tv_get_volume()
    print(f"\nOriginal volume: {orig}")
    results.append(test(
        "tv_set_volume(8)",
        lambda: tv_set_volume(8),
    ))
    # Restore
    if isinstance(orig, int):
        tv_set_volume(orig)
    elif isinstance(orig, str) and orig.isdigit():
        tv_set_volume(int(orig))

    results.append(test(
        "tv_notification",
        lambda: tv_notification("Hello from MCP! 🎉"),
    ))

    results.append(test(
        "tv_mute(True) then tv_mute(False)",
        lambda: (tv_mute(True), tv_mute(False))[-1],
    ))

    results.append(test("tv_get_current_app", tv_get_current_app))
    results.append(test("tv_get_inputs", tv_get_inputs))

    print(f"\n{'='*60}")
    passed = sum(results)
    total = len(results)
    print(f"Results: {passed}/{total} passed")
    print(f"{'='*60}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
