import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from port_monitor import PortMonitor, parse_ports

class PortMonitorTests(unittest.TestCase):
    def test_parse_ports_and_ranges(self):
        self.assertEqual(parse_ports("80,443,8000-8002"),[80,443,8000,8001,8002])
    def test_parse_ports_rejects_invalid(self):
        for value in ("0","65536","abc","9000-8000",""):
            with self.subTest(value=value), self.assertRaises(Exception): parse_ports(value)
    @patch("port_monitor.check_port",side_effect=["open","closed"])
    def test_initial_states_are_logged(self,_mock):
        with tempfile.TemporaryDirectory() as tmp:
            monitor=PortMonitor("127.0.0.1",[80,81],output=Path(tmp))
            rows=monitor.scan_once()
            self.assertEqual([r["status"] for r in rows],["open","closed"])
            self.assertTrue((Path(tmp)/"events.jsonl").exists())
            self.assertTrue((Path(tmp)/"events.csv").exists())
    @patch("port_monitor.check_port",side_effect=["closed","open"])
    def test_state_change_detected(self,_mock):
        with tempfile.TemporaryDirectory() as tmp:
            monitor=PortMonitor("localhost",[8080],output=Path(tmp))
            first=monitor.scan_once(); second=monitor.scan_once()
            self.assertEqual(first[0]["event"],"initial")
            self.assertEqual(second[0]["event"],"state_change")
            self.assertEqual(second[0]["previous_status"],"closed")
            self.assertEqual(second[0]["status"],"open")

if __name__=="__main__": unittest.main()
