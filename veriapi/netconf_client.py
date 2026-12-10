"""NETCONF module.  OWNER: Realeen

Connects to an IOS XE device over NETCONF (port 830) with ncclient and
returns data from its YANG models, e.g. the interface list.

Connection details come from environment variables (never hard-code
passwords in GitHub):
  NETCONF_HOST, NETCONF_PORT (default 830), NETCONF_USER, NETCONF_PASSWORD

TODO (owner):
  [ ] get_interfaces(): send a <get> with an ietf-interfaces filter,
      return a list of dicts: [{"name": ..., "enabled": ..., "description": ...}]
  [ ] get_hostname(): read Cisco-IOS-XE-native hostname
  [ ] Friendly NetconfError when the device is unreachable or login fails
  [ ] Unit tests in tests/test_netconf_client.py (mock ncclient's manager)
"""

from __future__ import annotations

import os
from typing import Any, Dict, List


class NetconfError(Exception):
    """Raised for any NETCONF problem the user should be told about."""


def connection_settings() -> Dict[str, Any]:
    """Read the device connection details from the environment."""
    return {
        "host": os.environ.get("NETCONF_HOST", ""),
        "port": int(os.environ.get("NETCONF_PORT", "830")),
        "username": os.environ.get("NETCONF_USER", ""),
        "password": os.environ.get("NETCONF_PASSWORD", ""),
    }


def get_interfaces() -> List[Dict[str, Any]]:
    """Return the device's interfaces. Not implemented yet."""
    raise NetconfError("NETCONF support is not implemented yet")
