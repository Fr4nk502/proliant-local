import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(__file__))
import monitor

SMART = """ID# ATTRIBUTE_NAME          FLAG     VALUE WORST THRESH TYPE      UPDATED  WHEN_FAILED RAW_VALUE
  9 Power_On_Hours          0x0032   100   100   000    Old_age   Always       -       8657
 12 Power_Cycle_Count       0x0032   100   100   000    Old_age   Always       -       1276
192 Unsafe_Shutdown_Count   0x0012   100   100   000    Old_age   Always       -       89
"""


class ClassifyTest(unittest.TestCase):
    def verdict(self, button=False, gap=113, delta=1):
        return monitor.classify(button, gap, delta)[0]

    def test_short_gap_and_power_cycle_is_a_probable_power_cut(self):
        self.assertIn("PROBABLE CORTE DE ENERGÍA", self.verdict(gap=113, delta=1))

    def test_long_gap_without_power_cycle_is_a_probable_watchdog_reset(self):
        self.assertIn("WATCHDOG", self.verdict(gap=155, delta=0))

    def test_power_cycle_with_long_gap_is_only_a_possible_power_cut(self):
        self.assertIn("POSIBLE CORTE DE ENERGÍA", self.verdict(gap=170, delta=1))

    def test_short_gap_without_power_cycle_is_undetermined(self):
        self.assertIn("indeterminada", self.verdict(gap=100, delta=0))

    def test_button_press_wins(self):
        self.assertIn("MANUAL", self.verdict(button=True, gap=155, delta=0))

    def test_missing_data_is_undetermined_and_never_crashes(self):
        verdict, evidence = monitor.classify(False, None, None)
        self.assertIn("indeterminada", verdict)
        self.assertEqual(evidence, [])

    def test_evidence_lines_report_the_numbers(self):
        _, evidence = monitor.classify(False, 113, 1)
        self.assertTrue(any("113 s" in e and "corta" in e for e in evidence))
        self.assertTrue(any("subió 1" in e for e in evidence))


class CountersTest(unittest.TestCase):
    def test_parses_the_ssd_counters(self):
        out = mock.Mock(stdout=SMART)
        with mock.patch.object(monitor.subprocess, "run", return_value=out):
            self.assertEqual(monitor.read_ssd_counters({"SMART_DEVICE": "/dev/sda"}),
                             {"Power_Cycle_Count": 1276, "Unsafe_Shutdown_Count": 89})

    def test_missing_smartctl_gives_no_counters(self):
        with mock.patch.object(monitor.subprocess, "run", side_effect=FileNotFoundError):
            self.assertEqual(monitor.read_ssd_counters({"SMART_DEVICE": "/dev/sda"}), {})


class DiskEventsTest(unittest.TestCase):
    REAL = [
        "2026-10-08T11:01:21-06:00 proliant-server kernel: ata4.00: exception Emask 0x0 SAct 0x0 SErr 0x0 action 0x6 frozen",
        "2026-10-08T11:01:21-06:00 proliant-server kernel: ata4.00: failed command: WRITE DMA",
        "2026-10-08T11:01:21-06:00 proliant-server kernel: ata4: hard resetting link",
        "2026-10-08T11:01:21-06:00 proliant-server kernel: ata4: link is slow to respond, please be patient (ready=0)",
        "2026-10-08T11:01:21-06:00 proliant-server kernel: ata4: SRST failed (errno=-16)",
        "2026-10-08T11:05:00-06:00 proliant-server kernel: blk_update_request: I/O error, dev sda, sector 1234",
        "2026-10-08T11:05:01-06:00 proliant-server kernel: EXT4-fs error (device dm-0): ext4_find_entry:1: inode #2",
        "2026-10-08T11:05:02-06:00 proliant-server kernel: ata4: limiting speed to UDMA/100:PIO4",
    ]
    NORMAL = [
        "2026-10-06T14:47:01-06:00 proliant-server kernel: ata4: SATA link up 3.0 Gbps (SStatus 123 SControl 300)",
        "2026-10-06T14:47:01-06:00 proliant-server kernel: ata4.00: configured for UDMA/133",
        "2026-10-06T14:47:01-06:00 proliant-server kernel: ata3: SATA link down (SStatus 0 SControl 300)",
        "2026-10-06T14:47:01-06:00 proliant-server kernel: ata4: EH complete",
        "2026-10-06T14:47:01-06:00 proliant-server kernel: ata4.00: ATA-10: KINGSTON SA400S37240G, SBFKB1H5, max UDMA/133",
        "2026-10-06T14:47:02-06:00 proliant-server kernel: EXT4-fs (sda2): mounted filesystem 0ebfab68 r/w with ordered data mode.",
        "2026-10-06T14:47:02-06:00 proliant-server kernel: [UFW BLOCK] IN=enp7s0 OUT= MAC=33:33:00:00:00:01",
    ]

    def test_detects_the_real_stall_and_io_errors(self):
        for line in self.REAL:
            self.assertTrue(monitor.DISK_EVENT_RE.search(line), line)

    def test_ignores_a_normal_boot(self):
        for line in self.NORMAL:
            self.assertIsNone(monitor.DISK_EVENT_RE.search(line), line)

    def test_report_is_limited_and_readable(self):
        text = monitor.format_disk_events(self.REAL + self.REAL)
        self.assertIn("16 evento(s)", text)
        self.assertIn("(+8 más)", text)
        self.assertEqual(len(text.splitlines()), 1 + monitor.MAX_EVENT_LINES)
        self.assertIn("2026-10-08 11:01:21 ata4.00: failed command: WRITE DMA", text)


class UpsCheckTest(unittest.TestCase):
    ONLINE = "battery.charge: 100\nups.load: 14\ninput.voltage: 118.2\nups.status: OL\n"
    ONBATT = "battery.charge: 85\nups.load: 15\ninput.voltage: 0.0\nups.status: OB DISCHRG\n"

    def test_online_returns_ok_and_summary(self):
        out = mock.Mock(returncode=0, stdout=self.ONLINE, stderr="")
        with mock.patch.object(monitor.subprocess, "run", return_value=out):
            problem, summary = monitor.check_ups({"UPS_NAME": "members-ups@localhost"})
        self.assertIsNone(problem)
        self.assertIn("OL 100%", summary)
        self.assertIn("14%", summary)
        self.assertIn("118.2V", summary)

    def test_on_battery_triggers_alert(self):
        out = mock.Mock(returncode=0, stdout=self.ONBATT, stderr="")
        with mock.patch.object(monitor.subprocess, "run", return_value=out):
            problem, _ = monitor.check_ups({"UPS_NAME": "members-ups@localhost"})
        self.assertIsNotNone(problem)
        self.assertIn("OB DISCHRG", problem)
        self.assertIn("85%", problem)

    def test_data_stale_triggers_alert(self):
        out = mock.Mock(returncode=1, stdout="", stderr="Error: Data stale\n")
        with mock.patch.object(monitor.subprocess, "run", return_value=out):
            problem, _ = monitor.check_ups({"UPS_NAME": "members-ups@localhost"})
        self.assertIsNotNone(problem)
        self.assertIn("Data stale", problem)

    def test_empty_ups_name_is_disabled(self):
        self.assertEqual(monitor.check_ups({"UPS_NAME": ""}), (None, ""))


class HttpCheckTest(unittest.TestCase):
    def test_401_basic_auth_counts_as_alive(self):
        err = monitor.urllib.error.HTTPError("http://127.0.0.1:5000/", 401, "Unauthorized", {}, None)
        with mock.patch.object(monitor.urllib.request, "urlopen", side_effect=err):
            self.assertIsNone(monitor.check_http({"HTTP_CHECKS": "http://127.0.0.1:5000/"}))

    def test_502_triggers_alert(self):
        err = monitor.urllib.error.HTTPError("http://127.0.0.1:5000/", 502, "Bad Gateway", {}, None)
        with mock.patch.object(monitor.urllib.request, "urlopen", side_effect=err):
            problem = monitor.check_http({"HTTP_CHECKS": "http://127.0.0.1:5000/"})
        self.assertIsNotNone(problem)
        self.assertIn("HTTP 502", problem)

    def test_connection_refused_triggers_alert(self):
        with mock.patch.object(monitor.urllib.request, "urlopen", side_effect=OSError("refused")):
            problem = monitor.check_http({"HTTP_CHECKS": "http://127.0.0.1:5000/"})
        self.assertIsNotNone(problem)
        self.assertIn("127.0.0.1:5000", problem)


if __name__ == "__main__":
    unittest.main()
