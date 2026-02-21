"""Tests for the GELF Logger config flow."""

from __future__ import annotations

from unittest.mock import patch

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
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


async def test_user_flow_success(hass: HomeAssistant) -> None:
    """Test successful user config flow."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    with (
        patch(
            "custom_components.gelf_logger.config_flow._validate_connection",
            return_value=True,
        ),
        patch(
            "custom_components.gelf_logger.config_flow._send_test_message",
        ),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_HOST: "192.168.1.100", CONF_PORT: 12201},
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "192.168.1.100:12201"
    assert result["data"] == {CONF_HOST: "192.168.1.100", CONF_PORT: 12201}
    assert result["options"] == {
        CONF_SOURCE_NAME: DEFAULT_SOURCE_NAME,
        CONF_COMPRESSION: DEFAULT_COMPRESSION,
        CONF_MIN_LEVEL: DEFAULT_MIN_LEVEL,
    }


async def test_user_flow_cannot_connect(hass: HomeAssistant) -> None:
    """Test config flow when connection validation fails."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    with patch(
        "custom_components.gelf_logger.config_flow._validate_connection",
        return_value=False,
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_HOST: "bad.host.invalid", CONF_PORT: 12201},
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_user_flow_already_configured(hass: HomeAssistant) -> None:
    """Test that only one instance can be configured."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="192.168.1.100:12201",
        data={CONF_HOST: "192.168.1.100", CONF_PORT: 12201},
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_options_flow(hass: HomeAssistant) -> None:
    """Test the options flow."""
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
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_SOURCE_NAME: "my-ha-server",
            CONF_COMPRESSION: False,
            CONF_MIN_LEVEL: "WARNING",
        },
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {
        CONF_SOURCE_NAME: "my-ha-server",
        CONF_COMPRESSION: False,
        CONF_MIN_LEVEL: "WARNING",
    }
