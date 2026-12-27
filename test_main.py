import struct
import unittest

from main import render_png_bytes


class TestEntryImage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = render_png_bytes()

    def test_png_signature(self):
        self.assertEqual(self.data[:8], b"\x89PNG\r\n\x1a\n")

    def test_ihdr_dimensions_1024(self):
        self.assertEqual(self.data[12:16], b"IHDR")
        width, height = struct.unpack(">II", self.data[16:24])
        self.assertEqual((width, height), (1024, 1024))

    def test_size_within_gate_limit(self):
        self.assertLessEqual(len(self.data), 1024 * 1024)
        self.assertGreater(len(self.data), 10000)

    def test_deterministic(self):
        self.assertEqual(render_png_bytes(), self.data)


if __name__ == "__main__":
    unittest.main()
