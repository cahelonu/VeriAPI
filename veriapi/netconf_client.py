"""NETCONF module.  OWNER: Realeen

Talks to a Cisco IOS XE device (CSR1000v or Catalyst 8000v) over NETCONF on
port 830, using the ncclient library. NETCONF sends XML over SSH; the data
follows YANG models:

* ietf-interfaces          interface names, descriptions, enabled state
* ietf-ip                  IPv4 addresses on each interface
* Cisco-IOS-XE-native      the device hostname

Connection details come from environment variables (or the .env file), so no
password is ever written in the code:
    NETCONF_HOST, NETCONF_PORT (default 830), NETCONF_USER, NETCONF_PASSWORD
"""

from __future__ import annotations

import os
import xml.etree.ElementTree as ET
from typing import Any, Dict, List

from ncclient import manager
from ncclient.operations.errors import TimeoutExpiredError
from ncclient.operations.rpc import RPCError
from ncclient.transport.errors import AuthenticationError, SSHError

# XML namespaces of the YANG models we read.
NS = {
    "if": "urn:ietf:params:xml:ns:yang:ietf-interfaces",
    "ip": "urn:ietf:params:xml:ns:yang:ietf-ip",
    "native": "http://cisco.com/ns/yang/Cisco-IOS-XE-native",
}

# Subtree filters: ask the device only for the part of the config we need.
INTERFACES_FILTER = '<interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces"/>'
HOSTNAME_FILTER = '<native xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-native"><hostname/></native>'


class NetconfError(Exception):
    """Raised for any NETCONF problem the user should be told about."""


def connection_settings() -> Dict[str, Any]:
    """Read the device connection details from the environment."""
    settings = {
        "host": os.environ.get("NETCONF_HOST", ""),
        "port": int(os.environ.get("NETCONF_PORT", "830") or 830),
        "username": os.environ.get("NETCONF_USER", ""),
        "password": os.environ.get("NETCONF_PASSWORD", ""),
    }
    env_names = {"host": "NETCONF_HOST", "username": "NETCONF_USER", "password": "NETCONF_PASSWORD"}
    missing = [env_names[key] for key in env_names if not settings[key]]
    if missing:
        raise NetconfError(f"missing settings: {', '.join(missing)} (put them in your .env file)")
    return settings


def connect(settings: Dict[str, Any] | None = None):
    """Open a NETCONF session. Use it in a `with` block so it closes."""
    settings = settings or connection_settings()
    try:
        return manager.connect(
            host=settings["host"],
            port=settings["port"],
            username=settings["username"],
            password=settings["password"],
            hostkey_verify=False,          # lab devices use self-signed SSH keys
            device_params={"name": "iosxe"},
            look_for_keys=False,
            allow_agent=False,
            timeout=15,
        )
    except AuthenticationError:
        raise NetconfError("login failed: check NETCONF_USER and NETCONF_PASSWORD") from None
    except (SSHError, OSError) as exc:
        raise NetconfError(f"could not reach {settings['host']}:{settings['port']} ({exc})") from None


def _get_config(session, subtree: str) -> ET.Element:
    """Run <get-config> on the running config with a subtree filter."""
    try:
        reply = session.get_config(source="running", filter=("subtree", subtree))
    except (RPCError, TimeoutExpiredError) as exc:
        raise NetconfError(f"the device rejected the request: {exc}") from None
    return ET.fromstring(reply.xml.encode() if isinstance(reply.xml, str) else reply.xml)


def parse_interfaces(root: ET.Element) -> List[Dict[str, Any]]:
    """Turn an ietf-interfaces reply into a list of simple dictionaries."""
    interfaces = []
    for iface in root.iter(f"{{{NS['if']}}}interface"):
        enabled_text = iface.findtext("if:enabled", default="true", namespaces=NS)
        address = iface.find("ip:ipv4/ip:address", NS)
        ipv4 = ""
        if address is not None:
            ip = address.findtext("ip:ip", default="", namespaces=NS)
            mask = address.findtext("ip:netmask", default="", namespaces=NS)
            ipv4 = f"{ip} / {mask}" if mask else ip
        interfaces.append({
            "name": iface.findtext("if:name", default="?", namespaces=NS),
            "description": iface.findtext("if:description", default="", namespaces=NS),
            "enabled": enabled_text.strip().lower() == "true",
            "ipv4": ipv4,
        })
    return interfaces


def parse_hostname(root: ET.Element) -> str:
    """Read the hostname from a Cisco-IOS-XE-native reply."""
    return root.findtext(".//native:hostname", default="", namespaces=NS)


def get_interfaces(session=None) -> List[Dict[str, Any]]:
    """Return the device's interfaces (name, description, enabled, ipv4)."""
    if session is None:
        with connect() as own_session:
            return parse_interfaces(_get_config(own_session, INTERFACES_FILTER))
    return parse_interfaces(_get_config(session, INTERFACES_FILTER))


def get_hostname(session=None) -> str:
    """Return the device's hostname."""
    if session is None:
        with connect() as own_session:
            return parse_hostname(_get_config(own_session, HOSTNAME_FILTER))
    return parse_hostname(_get_config(session, HOSTNAME_FILTER))


def get_device_summary() -> Dict[str, Any]:
    """Hostname, interfaces and capability count, using one session."""
    with connect() as session:
        return {
            "hostname": get_hostname(session),
            "interfaces": get_interfaces(session),
            "capabilities": len(list(session.server_capabilities)),
        }
