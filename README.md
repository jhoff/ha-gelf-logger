# GELF Logger for Home Assistant

Forward Home Assistant system logs to any GELF-compatible server via UDP. Hooks directly into HA's `system_log_event` bus — no automations, no REST commands, no fragile workarounds. UDP fire-and-forget means if your log server is down, HA doesn't notice or care.

## Compatible Servers

- [Graylog](https://graylog.org/)
- [Grafana Alloy](https://grafana.com/docs/alloy/) / Loki (via GELF input)
- [Logstash](https://www.elastic.co/logstash) (with GELF input plugin)
- Any server accepting GELF 1.1 UDP input

## Installation

### HACS (Recommended)

1. Open HACS in your Home Assistant instance
2. Click the three-dot menu → **Custom repositories**
3. Add `https://github.com/jhoff/ha-gelf-logger` as an **Integration**
4. Search for "GELF Logger" and install
5. Restart Home Assistant

### Manual

Copy the `custom_components/gelf_logger` directory into your `config/custom_components/` directory and restart Home Assistant.

## Configuration

### Setup

1. Go to **Settings → Devices & Services → Add Integration**
2. Search for "GELF Logger"
3. Enter your GELF server's **host** (IP or hostname) and **port** (default: 12201)
4. A test message ("GELF Logger connected") is sent to confirm the path works

### Options

After setup, click **Configure** on the integration to adjust:

| Option | Default | Description |
|--------|---------|-------------|
| Source name | `homeassistant` | The `host` field in GELF messages |
| Compression | Enabled | zlib-compress payloads before sending |
| Minimum level | `DEBUG` | Only forward logs at or above this level |

## GELF Fields Reference

Every log message is sent as a GELF 1.1 UDP message with these fields:

| Field | Type | Description |
|-------|------|-------------|
| `version` | string | Always `"1.1"` |
| `host` | string | Configurable source name |
| `short_message` | string | The log message |
| `full_message` | string | Exception/traceback if present |
| `timestamp` | float | Unix epoch timestamp |
| `level` | int | Syslog severity (see mapping below) |
| `_ha_level` | string | Original HA level (e.g. `"WARNING"`) |
| `_component` | string | HA logger name (e.g. `"homeassistant.components.sensor"`) |

### Level Mapping

| HA Level | Syslog Severity |
|----------|----------------|
| CRITICAL | 2 |
| ERROR | 3 |
| WARNING | 4 |
| INFO | 6 |
| DEBUG | 7 |

## Example: Graylog Pipeline Rules

Enrich messages with a human-readable severity name:

```
rule "Add severity name"
when
  true
then
  let severity = to_long($message.level);
  let name = lookup(
    value: severity,
    2: "CRITICAL",
    3: "ERROR",
    4: "WARNING",
    6: "INFO",
    7: "DEBUG",
    default: "UNKNOWN"
  );
  set_field("severity_name", name);
end
```

Filter to only HA component logs:

```
rule "Tag HA components"
when
  has_field("ha_level")
then
  let comp = to_string($message.component);
  set_field("ha_integration", regex_replace("^homeassistant\\.components\\.", comp, ""));
end
```

## Troubleshooting

### No messages appearing in your log server

- **Firewall rules**: Ensure UDP traffic on the configured port (default 12201) is allowed between your HA instance and the log server
- **Cross-VLAN**: If HA and your log server are on different VLANs, verify routing and firewall rules permit UDP traffic between the subnets
- **Server input**: Confirm your GELF server has a UDP input configured and listening on the expected port
- **Minimum level**: Check the integration options — if set to `WARNING`, `DEBUG` and `INFO` messages won't be forwarded

### Messages are truncated

Large tracebacks are automatically split into chunked GELF messages per the GELF 1.1 spec. If your server doesn't support chunked GELF, you may see truncated or missing messages. Graylog handles this natively.

### Integration won't set up

The setup step validates DNS resolution and socket creation. If setup fails:
- Verify the hostname resolves from the HA host
- Ensure no local firewall is blocking outbound UDP

## License

MIT
