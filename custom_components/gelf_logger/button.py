"""Button platform for GELF Logger — sends a test message on press."""

from __future__ import annotations

import logging
import time

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import encode_gelf, send_gelf_udp
from .const import (
    CONF_COMPRESSION,
    CONF_HOST,
    CONF_PORT,
    CONF_SOURCE_NAME,
    DEFAULT_COMPRESSION,
    DEFAULT_PORT,
    DEFAULT_SOURCE_NAME,
    GELF_VERSION,
)

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the GELF Logger test button."""
    async_add_entities([GelfTestButton(entry)])


class GelfTestButton(ButtonEntity):
    """Button that sends a test GELF message to the configured server."""

    _attr_has_entity_name = True
    _attr_name = "Send test message"
    _attr_icon = "mdi:send"

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize the button."""
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_test_button"

    async def async_press(self) -> None:
        """Send a test GELF message."""
        host = self._entry.data[CONF_HOST]
        port = self._entry.data.get(CONF_PORT, DEFAULT_PORT)
        options = self._entry.options
        source_name = options.get(CONF_SOURCE_NAME, DEFAULT_SOURCE_NAME)
        compress = options.get(CONF_COMPRESSION, DEFAULT_COMPRESSION)

        gelf_msg = {
            "version": GELF_VERSION,
            "host": source_name,
            "short_message": "GELF Logger test message",
            "full_message": "",
            "timestamp": time.time(),
            "level": 6,
            "_ha_level": "INFO",
            "_component": "custom_components.gelf_logger",
        }

        payload = encode_gelf(gelf_msg, compress)

        _LOGGER.info("Sending test GELF message to %s:%s", host, port)
        await self.hass.async_add_executor_job(send_gelf_udp, host, port, payload)
