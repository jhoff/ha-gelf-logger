"""Fixtures for GELF Logger tests."""

from __future__ import annotations

from unittest.mock import patch

import pytest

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
)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations for all tests."""
    yield


@pytest.fixture
def mock_config_entry_data() -> dict:
    """Return mock config entry data."""
    return {
        CONF_HOST: "192.168.1.100",
        CONF_PORT: DEFAULT_PORT,
    }


@pytest.fixture
def mock_config_entry_options() -> dict:
    """Return mock config entry options."""
    return {
        CONF_SOURCE_NAME: DEFAULT_SOURCE_NAME,
        CONF_COMPRESSION: DEFAULT_COMPRESSION,
        CONF_MIN_LEVEL: DEFAULT_MIN_LEVEL,
    }


@pytest.fixture
def mock_udp_socket():
    """Patch the UDP socket so no real packets are sent."""
    with patch("custom_components.gelf_logger.socket.socket") as mock_sock_class:
        mock_sock = mock_sock_class.return_value
        yield mock_sock
