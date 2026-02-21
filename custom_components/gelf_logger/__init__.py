"""GELF Logger — Forward Home Assistant logs to a GELF-compatible server via UDP."""

from __future__ import annotations

import json
import logging
import os
import socket
import struct
import time
import zlib
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback

from .const import (
    CONF_COMPRESSION,
    CONF_HOST,
    CONF_MIN_LEVEL,
    CONF_PORT,
    CONF_SOURCE_NAME,
    DEFAULT_COMPRESSION,
    DEFAULT_MIN_LEVEL,
    DEFAULT_PORT,
    DEFAULT_SOURCE_NAME,
    DOMAIN,
    GELF_CHUNK_MAGIC,
    GELF_MAX_CHUNK_SIZE,
    GELF_MAX_CHUNKS,
    GELF_VERSION,
    LEVEL_MAP,
    LEVEL_PRIORITY,
)

_LOGGER = logging.getLogger(__name__)


def build_gelf_message(
    event_data: dict[str, Any],
    source_name: str,
) -> dict[str, Any]:
    """Build a GELF 1.1 message dict from a system_log_event."""
    ha_level = event_data.get("level", "INFO").upper()
    message = (
        event_data.get("message", [""])[0]
        if isinstance(event_data.get("message"), list)
        else event_data.get("message", "")
    )

    if not message:
        message = "(empty)"

    exception = event_data.get("exception", "") or ""

    return {
        "version": GELF_VERSION,
        "host": source_name,
        "short_message": message,
        "full_message": exception,
        "timestamp": event_data.get("timestamp", time.time()),
        "level": LEVEL_MAP.get(ha_level, 6),
        "_ha_level": ha_level,
        "_component": event_data.get("name", "unknown"),
    }


def encode_gelf(message: dict[str, Any], compress: bool) -> bytes:
    """Encode a GELF message dict to bytes, optionally compressed."""
    data = json.dumps(message, separators=(",", ":")).encode("utf-8")
    if compress:
        data = zlib.compress(data)
    return data


def chunk_gelf(data: bytes) -> list[bytes]:
    """Split a GELF payload into chunked GELF messages if needed."""
    if len(data) <= GELF_MAX_CHUNK_SIZE:
        return [data]

    # 12 bytes overhead: 2 magic + 8 message ID + 1 seq num + 1 seq count
    chunk_data_size = GELF_MAX_CHUNK_SIZE - 12
    chunks_needed = (len(data) + chunk_data_size - 1) // chunk_data_size

    if chunks_needed > GELF_MAX_CHUNKS:
        # Truncate — better to send partial than nothing
        chunks_needed = GELF_MAX_CHUNKS

    message_id = os.urandom(8)
    result = []

    for i in range(chunks_needed):
        start = i * chunk_data_size
        end = start + chunk_data_size
        chunk = (
            GELF_CHUNK_MAGIC
            + message_id
            + struct.pack("BB", i, chunks_needed)
            + data[start:end]
        )
        result.append(chunk)

    return result


def send_gelf_udp(host: str, port: int, data: bytes) -> None:
    """Send GELF data via UDP, chunking if necessary. Never raises."""
    try:
        chunks = chunk_gelf(data)
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            for chunk in chunks:
                sock.sendto(chunk, (host, port))
        finally:
            sock.close()
        _LOGGER.debug("Sent GELF message (%d bytes) to %s:%s", len(data), host, port)
    except Exception:  # noqa: BLE001
        _LOGGER.exception("Failed to send GELF message to %s:%s", host, port)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up GELF Logger from a config entry."""
    host = entry.data[CONF_HOST]
    port = entry.data.get(CONF_PORT, DEFAULT_PORT)

    @callback
    def _handle_log_event(event: Event) -> None:
        """Handle a system_log_event."""
        try:
            data = event.data
            _LOGGER.debug("Received system_log_event: %s", data)
            ha_level = data.get("level", "INFO").upper()

            options = entry.options
            min_level = options.get(CONF_MIN_LEVEL, DEFAULT_MIN_LEVEL)
            if LEVEL_PRIORITY.get(ha_level, 0) < LEVEL_PRIORITY.get(min_level, 0):
                _LOGGER.debug("Filtered event: %s < min level %s", ha_level, min_level)
                return

            source_name = options.get(CONF_SOURCE_NAME, DEFAULT_SOURCE_NAME)
            compress = options.get(CONF_COMPRESSION, DEFAULT_COMPRESSION)

            gelf_msg = build_gelf_message(data, source_name)
            payload = encode_gelf(gelf_msg, compress)

            hass.async_add_executor_job(send_gelf_udp, host, port, payload)
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Error handling system_log_event")

    unsub = hass.bus.async_listen("system_log_event", _handle_log_event)
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = unsub

    _LOGGER.info(
        "GELF Logger started — listening for system_log_event, sending to %s:%s",
        host,
        port,
    )

    await hass.config_entries.async_forward_entry_setups(entry, ["button"])

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Handle options update — reload the entry to pick up new settings."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    await hass.config_entries.async_forward_entry_unload(entry, "button")
    unsub = hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    if unsub:
        unsub()
    return True
