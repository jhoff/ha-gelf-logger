"""Config flow for GELF Logger."""

from __future__ import annotations

import socket
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult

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
)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Optional(CONF_PORT, default=DEFAULT_PORT): vol.Coerce(int),
    }
)


def _validate_connection(host: str, port: int) -> bool:
    """Validate that we can create a UDP socket and resolve the host."""
    try:
        socket.getaddrinfo(host, port, type=socket.SOCK_DGRAM)
    except OSError:
        return False
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.close()
    except OSError:
        return False
    return True


def _send_test_message(host: str, port: int) -> None:
    """Send a test GELF message to confirm the path works."""
    import json
    import time
    import zlib

    payload = json.dumps(
        {
            "version": "1.1",
            "host": "homeassistant",
            "short_message": "GELF Logger connected",
            "timestamp": time.time(),
            "level": 6,
        }
    ).encode("utf-8")
    compressed = zlib.compress(payload)
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.sendto(compressed, (host, port))
        sock.close()
    except Exception:  # noqa: BLE001
        pass


class GelfLoggerConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for GELF Logger."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial setup step."""
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")

        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST]
            port = user_input[CONF_PORT]

            valid = await self.hass.async_add_executor_job(
                _validate_connection, host, port
            )

            if valid:
                await self.hass.async_add_executor_job(_send_test_message, host, port)
                return self.async_create_entry(
                    title=f"{host}:{port}",
                    data=user_input,
                    options={
                        CONF_SOURCE_NAME: DEFAULT_SOURCE_NAME,
                        CONF_COMPRESSION: DEFAULT_COMPRESSION,
                        CONF_MIN_LEVEL: DEFAULT_MIN_LEVEL,
                    },
                )
            errors["base"] = "cannot_connect"

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Get the options flow handler."""
        return GelfLoggerOptionsFlow(config_entry)


class GelfLoggerOptionsFlow(OptionsFlow):
    """Handle options flow for GELF Logger."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize options flow."""
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        options = self._config_entry.options

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional(
                        CONF_SOURCE_NAME,
                        default=options.get(CONF_SOURCE_NAME, DEFAULT_SOURCE_NAME),
                    ): str,
                    vol.Optional(
                        CONF_COMPRESSION,
                        default=options.get(CONF_COMPRESSION, DEFAULT_COMPRESSION),
                    ): bool,
                    vol.Optional(
                        CONF_MIN_LEVEL,
                        default=options.get(CONF_MIN_LEVEL, DEFAULT_MIN_LEVEL),
                    ): vol.In(["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]),
                }
            ),
        )
