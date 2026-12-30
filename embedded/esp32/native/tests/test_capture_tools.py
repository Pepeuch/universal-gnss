"""Software-only validation of the migrated Linux capture tools using a PTY."""
import io
import asyncio
import importlib.util
import os
from pathlib import Path
import pty
import sys
import termios
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from check_rtcm_usb import RtcmReader, crc24q, main, read_port
from check_rtcm_capture import compare, load_frames
from analyze_msm_chains import analyze


def frame(payload):
    body = bytes((0xd3, len(payload) >> 8, len(payload) & 255)) + payload
    return body + crc24q(body).to_bytes(3, 'big')


class CaptureTests(unittest.TestCase):
    def test_msm_groups_are_linked_by_mmi_not_raw_cross_gnss_epochs(self):
        def msm(kind, epoch, more, station=7):
            payload = bytearray(22)
            for offset, length, value in ((0, 12, kind), (12, 12, station),
                                          (24, 30, epoch), (54, 1, more)):
                for i in range(length):
                    if value & (1 << (length - 1 - i)):
                        payload[(offset + i) // 8] |= 1 << (7 - (offset + i) % 8)
            return frame(payload)
        data = b''.join(msm(kind, epoch, i != 3) for i, (kind, epoch) in enumerate(
            ((1077, 42), (1087, (3 << 27) + 10), (1097, 40), (1127, 25))))
        result = analyze(data, [0, 80, 160, 252])
        self.assertEqual(result['valid_frames'], 4)
        self.assertEqual(result['observed_chain_types'], {'1077,1087,1097,1127': 1})
        self.assertEqual(result['maximum_received_chain_span_ms'], 252)
        self.assertEqual(result['hypothetical_exclude_1087'],
                         {'whole_chains_rejected': 1, 'other_msm_frames_rejected_with_them': 3})
        result = analyze(msm(1077, 1, True) + msm(1077, 2, False))
        self.assertEqual(result['broken_boundaries'], 1)
        result = analyze(msm(1077, 1, True) + msm(1087, 2, False, station=8))
        self.assertEqual(result['broken_boundaries'], 1)
        result = analyze(frame(bytes.fromhex('4350')))
        self.assertEqual(result['short_msm_headers'], 1)

    def test_resource_fixture_frames_and_fixed_schedule(self):
        path=Path(__file__).resolve().parents[1]/'tools/resource_test_caster.py'
        spec=importlib.util.spec_from_file_location('resource_fixture',path)
        fixture=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture)
        for size in (22,256,1023):
            raw=fixture.make_frame(crc24q,1077,23,size)
            self.assertEqual(RtcmReader().feed(raw),[raw])
            kind,sequence,sent=fixture.identity(raw)
            self.assertEqual((kind,sequence),(1077,23));self.assertGreater(sent,0)
        for kind,size in ((1077,21),(1077,1024),(4096,22)):
            with self.assertRaises(ValueError):fixture.make_frame(crc24q,kind,0,size)
        self.assertEqual(fixture.next_deadline(10,10.001,.02),(10.02,0))
        deadline,missed=fixture.next_deadline(10,10.075,.02)
        self.assertAlmostEqual(deadline,10.08);self.assertEqual(missed,3)
        class Writer:
            async def drain(self):
                raise TimeoutError('controlled fixture timeout')
            def write(self,raw):pass
        stats={'source_frames':0,'source_bytes':0,'source_write_timeouts':0}
        with self.assertRaises(TimeoutError):asyncio.run(fixture.send_source({Writer()},b'x',stats))
        self.assertEqual(stats,{'source_frames':0,'source_bytes':0,'source_write_timeouts':1})

    def test_explicit_uart_baud_8n1_order_and_restoration(self):
        for baud in (115200, 230400, 460800, 921600):
            with self.subTest(baud=baud):
                master, slave = pty.openpty()
                saved = termios.tcgetattr(slave)
                payload = frame(b'\x00\xd3\x13\x11\r\n\xff') + frame(bytes(range(64)))
                capture, failures = io.BytesIO(), []
                def writer():
                    try:
                        deadline = time.monotonic() + 1
                        while True:
                            current = termios.tcgetattr(slave)
                            if current[4] == current[5] == getattr(termios, f'B{baud}'):
                                break
                            if time.monotonic() > deadline:
                                raise AssertionError('UART baud never applied')
                            time.sleep(0.001)
                        self.assertEqual(current[2] & termios.CSIZE, termios.CS8)
                        self.assertFalse(current[2] & (termios.PARENB | termios.CSTOPB | getattr(termios, 'CRTSCTS', 0)))
                        self.assertFalse(current[0] & (termios.IXON | termios.IXOFF | termios.IXANY))
                        for start in range(0, len(payload), 7):
                            os.write(master, payload[start:start+7])
                    except Exception as error:
                        failures.append(error)
                thread = threading.Thread(target=writer)
                thread.start()
                try:
                    result = read_port(os.ttyname(slave), frames=2, timeout=2, output=capture, baud=baud)
                    self.assertEqual(result['host_baud'], baud)
                    self.assertEqual(result['noise_bytes'], 0)
                    self.assertEqual(capture.getvalue(), payload)
                    self.assertEqual(termios.tcgetattr(slave), saved)
                finally:
                    thread.join(timeout=2)
                    os.close(slave)
                    os.close(master)
                self.assertFalse(thread.is_alive())
                self.assertEqual(failures, [])

    def test_invalid_uart_baud_never_opens_a_device(self):
        with patch('check_rtcm_usb.os.open') as opened:
            for baud in (-1, 0, 9600, True, '115200'):
                with self.assertRaises(ValueError):
                    read_port('/must/not/open', baud=baud)
            opened.assert_not_called()

    def test_uart_settings_restored_on_timeout(self):
        master, slave = pty.openpty()
        saved = termios.tcgetattr(slave)
        try:
            with self.assertRaises(TimeoutError):
                read_port(os.ttyname(slave), frames=1, timeout=0.02, baud=230400)
            self.assertEqual(termios.tcgetattr(slave), saved)
        finally:
            os.close(slave)
            os.close(master)

    def test_arbitrary_splits_and_crc(self):
        original = frame(bytes(range(255))) + frame(b'\0\r\n\xff')
        reader, frames = RtcmReader(), []
        for value in original:
            frames.extend(reader.feed(bytes((value,))))
        self.assertEqual(b''.join(frames), original)
        self.assertFalse(reader.pending)
        bad = bytearray(frame(b'payload')); bad[-1] ^= 1
        with self.assertRaisesRegex(ValueError, 'CRC24Q'):
            RtcmReader().feed(bad)

    def test_no_log_pollution_or_reserved_header(self):
        for raw in (b'boot: hello\r\n', b'\xd3\xfc\x01'):
            with self.assertRaises(ValueError):
                RtcmReader().feed(raw)

    def test_order_and_loss_reporting(self):
        one, two = frame(b'one'), frame(b'two')
        self.assertTrue(compare([one, two], [one, two])['identical_order_and_bytes'])
        self.assertFalse(compare([one, two], [two, one])['identical_order_and_bytes'])
        self.assertEqual(compare([one, two], [one])['missing_frames'], 1)

    def test_raw_linux_pty(self):
        master, slave = pty.openpty()
        original = frame(bytes(i % 256 for i in range(1023))) + frame(b'next')
        capture = io.BytesIO()
        def writer():
            time.sleep(0.03)
            for start in range(0, len(original), 17):
                os.write(master, original[start:start+17])
        thread = threading.Thread(target=writer); thread.start()
        try:
            result = read_port(os.ttyname(slave), frames=2, timeout=2, output=capture)
            self.assertEqual(result['frames'], 2)
            self.assertEqual(result['crc24q'], 'pass')
            self.assertEqual(result['noise_bytes'], 0)
            self.assertEqual(capture.getvalue(), original)
        finally:
            thread.join(timeout=2); os.close(slave); os.close(master)
        self.assertFalse(thread.is_alive())

    def test_incomplete_file_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'capture.bin'; path.write_bytes(frame(b'complete')[:-1])
            with self.assertRaisesRegex(ValueError, 'incomplete'):
                load_frames(path)
            self.assertEqual(main(['/must/not/open/a/device', '--output', str(path)]), 1)
            self.assertEqual(path.read_bytes(), frame(b'complete')[:-1])


if __name__ == '__main__':
    unittest.main()
