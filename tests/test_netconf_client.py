"""Tests for netconf_client.py. ncclient is mocked, so no router is needed."""

import os
import unittest
from unittest import mock

from ncclient.transport.errors import AuthenticationError, SSHError

from veriapi import netconf_client
from veriapi.netconf_client import NetconfError

INTERFACES_REPLY = """
<rpc-reply xmlns="urn:ietf:params:xml:ns:netconf:base:1.0" message-id="1">
  <data>
    <interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
      <interface>
        <name>GigabitEthernet1</name>
        <description>VBox uplink</description>
        <enabled>true</enabled>
        <ipv4 xmlns="urn:ietf:params:xml:ns:yang:ietf-ip">
          <address><ip>192.168.56.101</ip><netmask>255.255.255.0</netmask></address>
        </ipv4>
      </interface>
      <interface>
        <name>Loopback1</name>
        <enabled>false</enabled>
      </interface>
    </interfaces>
  </data>
</rpc-reply>"""

HOSTNAME_REPLY = """
<rpc-reply xmlns="urn:ietf:params:xml:ns:netconf:base:1.0" message-id="2">
  <data>
    <native xmlns="http://cisco.com/ns/yang/Cisco-IOS-XE-native"><hostname>CSR1kv</hostname></native>
  </data>
</rpc-reply>"""

SETTINGS = {"NETCONF_HOST": "192.168.56.101", "NETCONF_PORT": "830",
            "NETCONF_USER": "cisco", "NETCONF_PASSWORD": "secret"}


def fake_session():
    """A stand-in for an ncclient manager session."""
    session = mock.MagicMock()

    def get_config(source, filter):
        reply = mock.Mock()
        reply.xml = HOSTNAME_REPLY if "hostname" in filter[1] else INTERFACES_REPLY
        return reply

    session.get_config.side_effect = get_config
    session.server_capabilities = ["cap1", "cap2", "cap3"]
    session.__enter__.return_value = session
    return session


class SettingsTests(unittest.TestCase):
    @mock.patch.dict(os.environ, SETTINGS, clear=True)
    def test_reads_environment(self):
        settings = netconf_client.connection_settings()
        self.assertEqual(settings["host"], "192.168.56.101")
        self.assertEqual(settings["port"], 830)

    @mock.patch.dict(os.environ, {}, clear=True)
    def test_missing_settings(self):
        with self.assertRaises(NetconfError) as ctx:
            netconf_client.connection_settings()
        self.assertIn("NETCONF_HOST", str(ctx.exception))


class ParsingTests(unittest.TestCase):
    def test_interfaces(self):
        import xml.etree.ElementTree as ET
        interfaces = netconf_client.parse_interfaces(ET.fromstring(INTERFACES_REPLY))
        self.assertEqual(len(interfaces), 2)
        self.assertEqual(interfaces[0]["name"], "GigabitEthernet1")
        self.assertEqual(interfaces[0]["ipv4"], "192.168.56.101 / 255.255.255.0")
        self.assertTrue(interfaces[0]["enabled"])
        self.assertFalse(interfaces[1]["enabled"])
        self.assertEqual(interfaces[1]["ipv4"], "")

    def test_hostname(self):
        import xml.etree.ElementTree as ET
        self.assertEqual(netconf_client.parse_hostname(ET.fromstring(HOSTNAME_REPLY)), "CSR1kv")


@mock.patch.dict(os.environ, SETTINGS, clear=True)
class DeviceTests(unittest.TestCase):
    # A full summary uses one session for everything
    @mock.patch("veriapi.netconf_client.manager.connect")
    def test_device_summary(self, connect):
        connect.return_value = fake_session()
        summary = netconf_client.get_device_summary()
        self.assertEqual(summary["hostname"], "CSR1kv")
        self.assertEqual(len(summary["interfaces"]), 2)
        self.assertEqual(summary["capabilities"], 3)
        self.assertEqual(connect.call_args.kwargs["port"], 830)
        self.assertFalse(connect.call_args.kwargs["hostkey_verify"])

    # Wrong password -> friendly error
    @mock.patch("veriapi.netconf_client.manager.connect", side_effect=AuthenticationError("bad"))
    def test_login_failure(self, connect):
        with self.assertRaises(NetconfError) as ctx:
            netconf_client.get_interfaces()
        self.assertIn("login failed", str(ctx.exception))

    # Device switched off -> friendly error
    @mock.patch("veriapi.netconf_client.manager.connect", side_effect=SSHError("no route"))
    def test_unreachable(self, connect):
        with self.assertRaises(NetconfError) as ctx:
            netconf_client.get_hostname()
        self.assertIn("could not reach", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
