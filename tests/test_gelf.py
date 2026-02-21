"""Tests for GELF encoding, compression, and chunking."""

from __future__ import annotations

import json
import zlib

from custom_components.gelf_logger import (
    build_gelf_message,
    chunk_gelf,
    encode_gelf,
)
from custom_components.gelf_logger.const import (
    GELF_CHUNK_MAGIC,
    GELF_MAX_CHUNK_SIZE,
    GELF_VERSION,
)


def test_build_gelf_message_basic():
    """Test building a basic GELF message."""
    event_data = {
        "level": "WARNING",
        "message": ["Something went wrong"],
        "name": "homeassistant.components.sensor",
        "timestamp": 1700000000.0,
        "exception": "",
    }

    msg = build_gelf_message(event_data, "homeassistant")

    assert msg["version"] == GELF_VERSION
    assert msg["host"] == "homeassistant"
    assert msg["short_message"] == "Something went wrong"
    assert msg["full_message"] == ""
    assert msg["timestamp"] == 1700000000.0
    assert msg["level"] == 4  # WARNING -> syslog 4
    assert msg["_ha_level"] == "WARNING"
    assert msg["_component"] == "homeassistant.components.sensor"


def test_build_gelf_message_with_exception():
    """Test that exception text goes into full_message."""
    event_data = {
        "level": "ERROR",
        "message": ["Boom"],
        "name": "custom_components.test",
        "timestamp": 1700000001.0,
        "exception": "Traceback (most recent call last):\n  File ...\nValueError: bad",
    }

    msg = build_gelf_message(event_data, "myha")
    assert msg["full_message"].startswith("Traceback")
    assert msg["level"] == 3  # ERROR -> syslog 3


def test_build_gelf_message_string_message():
    """Test that a plain string message (not list) is handled."""
    event_data = {
        "level": "INFO",
        "message": "Plain string message",
        "name": "test",
        "timestamp": 1700000002.0,
    }

    msg = build_gelf_message(event_data, "homeassistant")
    assert msg["short_message"] == "Plain string message"


def test_build_gelf_message_empty_message():
    """Test that empty message gets a placeholder."""
    event_data = {
        "level": "DEBUG",
        "message": "",
        "name": "test",
        "timestamp": 1700000003.0,
    }

    msg = build_gelf_message(event_data, "homeassistant")
    assert msg["short_message"] == "(empty)"


def test_build_gelf_message_level_mapping():
    """Test all HA levels map to correct syslog severities."""
    level_map = {
        "CRITICAL": 2,
        "ERROR": 3,
        "WARNING": 4,
        "INFO": 6,
        "DEBUG": 7,
    }
    for ha_level, expected_syslog in level_map.items():
        event_data = {
            "level": ha_level,
            "message": "test",
            "name": "test",
            "timestamp": 1700000000.0,
        }
        msg = build_gelf_message(event_data, "ha")
        assert msg["level"] == expected_syslog, f"Failed for {ha_level}"


def test_encode_gelf_uncompressed():
    """Test encoding without compression."""
    msg = {"version": "1.1", "host": "ha", "short_message": "test"}
    data = encode_gelf(msg, compress=False)
    decoded = json.loads(data)
    assert decoded["short_message"] == "test"


def test_encode_gelf_compressed():
    """Test encoding with compression."""
    msg = {"version": "1.1", "host": "ha", "short_message": "test"}
    data = encode_gelf(msg, compress=True)

    # Should be zlib compressed
    decompressed = zlib.decompress(data)
    decoded = json.loads(decompressed)
    assert decoded["short_message"] == "test"


def test_chunk_gelf_small_message():
    """Test that small messages are returned as a single chunk."""
    data = b"x" * 100
    chunks = chunk_gelf(data)
    assert len(chunks) == 1
    assert chunks[0] == data


def test_chunk_gelf_large_message():
    """Test that large messages are split into chunks."""
    # Create a payload larger than max chunk size
    data = b"x" * (GELF_MAX_CHUNK_SIZE * 2 + 100)
    chunks = chunk_gelf(data)

    assert len(chunks) == 3

    for i, chunk in enumerate(chunks):
        # Each chunk starts with magic bytes
        assert chunk[:2] == GELF_CHUNK_MAGIC
        # Bytes 10-11 are sequence number and count
        assert chunk[10] == i
        assert chunk[11] == 3


def test_chunk_gelf_consistent_message_id():
    """Test that all chunks share the same message ID."""
    data = b"x" * (GELF_MAX_CHUNK_SIZE * 3)
    chunks = chunk_gelf(data)

    message_ids = {chunk[2:10] for chunk in chunks}
    assert len(message_ids) == 1  # All chunks have the same message ID


def test_chunk_gelf_exactly_at_boundary():
    """Test chunking when data is exactly at the chunk size boundary."""
    data = b"x" * GELF_MAX_CHUNK_SIZE
    chunks = chunk_gelf(data)
    assert len(chunks) == 1  # Exactly at boundary, no chunking needed


def test_chunk_gelf_one_byte_over():
    """Test chunking when data is one byte over the chunk size."""
    data = b"x" * (GELF_MAX_CHUNK_SIZE + 1)
    chunks = chunk_gelf(data)
    assert len(chunks) == 2
