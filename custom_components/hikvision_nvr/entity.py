"""Shared entity base."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import HikvisionCoordinator
from .isapi import Channel


class HikvisionEntity(CoordinatorEntity[HikvisionCoordinator]):
    """Base for anything belonging to an NVR."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: HikvisionCoordinator, channel: Channel | None = None
    ) -> None:
        super().__init__(coordinator)
        self.channel = channel
        info = coordinator.api.device_info
        nvr_id = (DOMAIN, coordinator.device_id)

        if channel is None:
            # async_setup_entry registers the NVR itself, with its model,
            # firmware, serial and MAC. Pointing at it is enough; repeating the
            # details would be a second place for them to be wrong.
            self._attr_device_info = DeviceInfo(identifiers={nvr_id})
        else:
            # Each camera is its own device, hung off the NVR. Lets users assign
            # cameras to areas independently.
            #
            # Home Assistant 2026.8 replaced via_device with via_device_id, and
            # refuses to add an entity that still sends the old one whenever it
            # cannot trace the call back to this integration. That was every
            # camera after the first.
            link = (
                {"via_device_id": coordinator.nvr_device_id}
                if "via_device_id" in DeviceInfo.__annotations__
                else {"via_device": nvr_id}
            )
            self._attr_device_info = DeviceInfo(
                identifiers={(DOMAIN, f"{coordinator.device_id}_{channel.id}")},
                name=channel.name,
                manufacturer="Hikvision",
                model=f"{info.get('model', 'NVR')} channel {channel.id}",
                configuration_url=(
                    f"http://{channel.ip_address}" if channel.ip_address else None
                ),
                **link,
            )
