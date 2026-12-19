"""Check that a channel finds its Hikvision Bridge camera. No Home Assistant:

    python tests/test_camera_ids.py
"""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "hikvision_nvr"


def main() -> None:
    package = types.ModuleType("nvr")
    package.__path__ = [str(COMPONENT)]
    sys.modules["nvr"] = package
    spec = importlib.util.spec_from_file_location(
        "nvr.camera_ids", COMPONENT / "camera_ids.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    # The shape Hikvision Bridge 0.9.30 registered for this serial format.
    assert module.camera_unique_ids(
        "DS-7608NI-K2-8P0123456789ABCD", "DS-7608NI-K2/8P0123456789ABCD", 4
    ) == [
        ("hikvision_nvr", "DS-7608NI-K2-8P0123456789ABCD_4_camera"),
        ("hikvision_nvr", "DS-7608NI-K2/8P0123456789ABCD_4_camera"),
        ("hikvision_bridge", "ds7608nik28p0123456789abcd_ch4_stream_2"),
        ("hikvision_bridge", "ds7608nik28p0123456789abcd_ch4_stream_1"),
    ]
    print("ok")


if __name__ == "__main__":
    main()
