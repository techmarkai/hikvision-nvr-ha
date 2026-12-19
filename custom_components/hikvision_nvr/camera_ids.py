"""Which camera entities can show a channel, best first.

No Home Assistant imports, so it can be tested on its own.
"""

from __future__ import annotations

import re

from .const import DOMAIN

BRIDGE_DOMAIN = "hikvision_bridge"


def camera_unique_ids(
    slug: str, serial: str, channel_id: int
) -> list[tuple[str, str]]:
    """``(platform, unique_id)`` pairs for a channel, in order of preference.

    Our own camera first, under both the migrated id and the raw-serial one it
    replaced. Then Hikvision Bridge's: people run the two side by side against
    the same recorder and switch our cameras off in favour of its own, and it
    derives its ids from the same serial, so the match is exact rather than a
    guess at names. Sub stream before main, which is what a live tile wants.
    """
    bridge = re.sub(r"[^a-z0-9]", "", serial.lower())
    return [
        (DOMAIN, f"{slug}_{channel_id}_camera"),
        (DOMAIN, f"{serial}_{channel_id}_camera"),
        (BRIDGE_DOMAIN, f"{bridge}_ch{channel_id}_stream_2"),
        (BRIDGE_DOMAIN, f"{bridge}_ch{channel_id}_stream_1"),
    ]
