"""Constants for the GELF Logger integration."""

DOMAIN = "gelf_logger"

CONF_HOST = "host"
CONF_PORT = "port"
CONF_SOURCE_NAME = "source_name"
CONF_COMPRESSION = "compression"
CONF_MIN_LEVEL = "min_level"

DEFAULT_PORT = 12201
DEFAULT_SOURCE_NAME = "homeassistant"
DEFAULT_COMPRESSION = True
DEFAULT_MIN_LEVEL = "DEBUG"

GELF_VERSION = "1.1"
GELF_MAX_CHUNK_SIZE = 8192
GELF_CHUNK_MAGIC = b"\x1e\x0f"
GELF_MAX_CHUNKS = 128

# HA log level -> syslog severity
LEVEL_MAP: dict[str, int] = {
    "CRITICAL": 2,
    "ERROR": 3,
    "WARNING": 4,
    "INFO": 6,
    "DEBUG": 7,
}

LEVEL_PRIORITY: dict[str, int] = {
    "DEBUG": 0,
    "INFO": 1,
    "WARNING": 2,
    "ERROR": 3,
    "CRITICAL": 4,
}
