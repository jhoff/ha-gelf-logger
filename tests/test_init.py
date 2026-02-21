"""Tests for the GELF Logger integration setup and event handling."""

from __future__ import annotations

from unittest.mock import patch

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.gelf_logger.const import (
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
)


def _create_config_entry(hass: HomeAssistant) -> MockConfigEntry:
    """Create and register a mock config entry."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="192.168.1.100:12201",
        data={CONF_HOST: "192.168.1.100", CONF_PORT: DEFAULT_PORT},
        options={
            CONF_SOURCE_NAME: DEFAULT_SOURCE_NAME,
            CONF_COMPRESSION: DEFAULT_COMPRESSION,
            CONF_MIN_LEVEL: DEFAULT_MIN_LEVEL,
        },
    )
    entry.add_to_hass(hass)
    return entry


async def test_setup_entry(hass: HomeAssistant) -> None:
    """Test that setup registers the event listener."""
    entry = _create_config_entry(hass)

    with patch("custom_components.gelf_logger.send_gelf_udp"):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.entry_id in hass.data[DOMAIN]


async def test_unload_entry(hass: HomeAssistant) -> None:
    """Test that unload removes the event listener."""
    entry = _create_config_entry(hass)

    with patch("custom_components.gelf_logger.send_gelf_udp"):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.entry_id not in hass.data.get(DOMAIN, {})


async def test_event_listener_fires_gelf(hass: HomeAssistant) -> None:
    """Test that a system_log_event triggers a GELF UDP send."""
    entry = _create_config_entry(hass)

    with patch("custom_components.gelf_logger.send_gelf_udp") as mock_send:
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        hass.bus.async_fire(
            "system_log_event",
            {
                "level": "ERROR",
                "message": ["Something broke"],
                "name": "homeassistant.components.sensor",
                "timestamp": 1700000000.0,
                "exception": "",
            },
        )
        await hass.async_block_till_done()

        assert mock_send.call_count == 1
        call_args = mock_send.call_args
        assert call_args[0][0] == "192.168.1.100"
        assert call_args[0][1] == DEFAULT_PORT


async def test_event_listener_respects_min_level(hass: HomeAssistant) -> None:
    """Test that events below the minimum level are filtered out."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="192.168.1.100:12201",
        data={CONF_HOST: "192.168.1.100", CONF_PORT: DEFAULT_PORT},
        options={
            CONF_SOURCE_NAME: DEFAULT_SOURCE_NAME,
            CONF_COMPRESSION: DEFAULT_COMPRESSION,
            CONF_MIN_LEVEL: "WARNING",
        },
    )
    entry.add_to_hass(hass)

    with patch("custom_components.gelf_logger.send_gelf_udp") as mock_send:
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        # DEBUG should be filtered
        hass.bus.async_fire(
            "system_log_event",
            {
                "level": "DEBUG",
                "message": ["Debug noise"],
                "name": "test",
                "timestamp": 1700000000.0,
            },
        )
        await hass.async_block_till_done()
        assert mock_send.call_count == 0

        # INFO should be filtered
        hass.bus.async_fire(
            "system_log_event",
            {
                "level": "INFO",
                "message": ["Info noise"],
                "name": "test",
                "timestamp": 1700000001.0,
            },
        )
        await hass.async_block_till_done()
        assert mock_send.call_count == 0

        # WARNING should pass
        hass.bus.async_fire(
            "system_log_event",
            {
                "level": "WARNING",
                "message": ["A warning"],
                "name": "test",
                "timestamp": 1700000002.0,
            },
        )
        await hass.async_block_till_done()
        assert mock_send.call_count == 1

        # ERROR should pass
        hass.bus.async_fire(
            "system_log_event",
            {
                "level": "ERROR",
                "message": ["An error"],
                "name": "test",
                "timestamp": 1700000003.0,
            },
        )
        await hass.async_block_till_done()
        assert mock_send.call_count == 2


async def test_event_listener_never_crashes(hass: HomeAssistant) -> None:
    """Test that exceptions in the handler are swallowed silently."""
    entry = _create_config_entry(hass)

    with patch(
        "custom_components.gelf_logger.build_gelf_message",
        side_effect=RuntimeError("kaboom"),
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        # This should not raise
        hass.bus.async_fire(
            "system_log_event",
            {
                "level": "ERROR",
                "message": ["test"],
                "name": "test",
                "timestamp": 1700000000.0,
            },
        )
        await hass.async_block_till_done()
