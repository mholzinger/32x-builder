#!/usr/bin/env python3
"""Exercise the two things in baseline.py that go stale: diag indices and symbols.

The emulator run is not covered here; these are the parsers that silently
produce wrong numbers when the header or the linker output moves.
"""
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import baseline


class DiagIndices(unittest.TestCase):
    def parse(self, text):
        with tempfile.NamedTemporaryFile('w', suffix='.h', delete=False) as fh:
            fh.write(text)
            path = Path(fh.name)
        self.addCleanup(path.unlink)
        return baseline.diag_indices(path)

    def test_implicit_and_explicit_values(self):
        idx, size = self.parse('''
#define DIAG_CFG_SIZE 12
enum {
    DIAG_FIRST = 8,
    DIAG_SECOND,
    DIAG_THIRD = 11
};
''')
        self.assertEqual(idx, {'FIRST': 8, 'SECOND': 9, 'THIRD': 11})
        self.assertEqual(size, 12)

    def test_commented_out_member_is_ignored(self):
        idx, _ = self.parse('''
#define DIAG_CFG_SIZE 10
enum {
    DIAG_LIVE = 8,
    /* DIAG_RETIRED = 9, */
    DIAG_NEXT        // DIAG_ALSO_NOT_REAL
};
''')
        self.assertEqual(idx, {'LIVE': 8, 'NEXT': 9})

    def test_flag_past_cfg_size_is_refused(self):
        """The bug this guards: a new flag added without raising DIAG_CFG_SIZE
        writes a byte outside the block the ROM actually reserves."""
        with self.assertRaises(SystemExit) as caught:
            self.parse('''
#define DIAG_CFG_SIZE 9
enum {
    DIAG_FINE = 8,
    DIAG_OVER_THE_EDGE
};
''')
        self.assertIn('DIAG_CFG_SIZE is 9', str(caught.exception))

    def test_missing_enum_is_refused(self):
        with self.assertRaises(SystemExit):
            self.parse('#define DIAG_CFG_SIZE 4\n')


class SdramOffsets(unittest.TestCase):
    def lst(self, text):
        with tempfile.NamedTemporaryFile('w', suffix='.lst', delete=False) as fh:
            fh.write(text)
            path = Path(fh.name)
        self.addCleanup(path.unlink)
        return path

    def test_lto_suffix_is_stripped(self):
        """GCC renames file statics (_frame_count -> _frame_count.33) and the
        number changes between builds, so the bare name has to match."""
        path = self.lst('0600d100 B _prof_dda_steps\n'
                        '060179f4 b _frame_count.33\n')
        got = baseline.sdram_offsets(path, ['_frame_count', '_prof_dda_steps'])
        self.assertEqual(got, {'_frame_count': 0x179f4,
                               '_prof_dda_steps': 0xd100})

    def test_first_match_wins(self):
        path = self.lst('060179f4 b _frame_count.33\n'
                        '0601ffff b _frame_count.99\n')
        self.assertEqual(baseline.sdram_offsets(path, ['_frame_count']),
                         {'_frame_count': 0x179f4})

    def test_symbol_outside_sdram_is_refused(self):
        """A ROM-resident address here means the wrong .lst was passed, which
        would otherwise dump an arbitrary slice of SDRAM and report it."""
        path = self.lst('02004800 T _frame_count\n')
        with self.assertRaises(SystemExit) as caught:
            baseline.sdram_offsets(path, ['_frame_count'])
        self.assertIn('not in SDRAM', str(caught.exception))

    def test_missing_symbol_is_refused(self):
        path = self.lst('0600d100 B _prof_dda_steps\n')
        with self.assertRaises(SystemExit):
            baseline.sdram_offsets(path, ['_frame_count'])


class Patch(unittest.TestCase):
    def rom(self):
        return b'\x00' * 64 + b'DIAGCFG1' + b'\x00' * 64

    def test_sets_byte_at_the_derived_index(self):
        out = baseline.patch(self.rom(), {'THING': 10}, {'THING': 3})
        self.assertEqual(out[64 + 10], 3)
        self.assertEqual(len(out), len(self.rom()))

    def test_layout_is_untouched_apart_from_the_flag(self):
        base = self.rom()
        out = baseline.patch(base, {'THING': 10}, {'THING': 3})
        differing = [i for i in range(len(base)) if base[i] != out[i]]
        self.assertEqual(differing, [74])

    def test_unknown_flag_is_refused(self):
        with self.assertRaises(SystemExit):
            baseline.patch(self.rom(), {'THING': 10}, {'MYSTERY': 1})

    def test_value_wider_than_a_byte_is_refused(self):
        with self.assertRaises(SystemExit):
            baseline.patch(self.rom(), {'THING': 10}, {'THING': 256})

    def test_duplicate_magic_is_refused(self):
        with self.assertRaises(SystemExit):
            baseline.patch(self.rom() + b'DIAGCFG1', {'THING': 10}, {})


class CounterWidths(unittest.TestCase):
    def test_frame_count_is_read_as_32_bit(self):
        """Read as 16-bit it returns the low half and silently wraps at 65535,
        and at the wrong offset it reads zero -- both seen in practice."""
        self.assertEqual(baseline.COUNTERS['_frame_count'], 4)
        packed = struct.pack('>I', 70000)
        self.assertEqual(struct.unpack('>I', packed)[0], 70000)
        self.assertNotEqual(struct.unpack('>H', packed[2:])[0], 70000)

    def test_prof_counters_are_16_bit(self):
        for name, width in baseline.COUNTERS.items():
            if name != '_frame_count':
                self.assertEqual(width, 2, name)


class RealHeader(unittest.TestCase):
    """The repo's own diag_cfg.h has to parse, and the flags this tool forces
    by name have to exist in it."""

    def test_repo_header_parses_and_has_the_harness_flags(self):
        idx, size = baseline.diag_indices()
        for flag in baseline.HARNESS:
            self.assertIn(flag, idx)
        self.assertIn('GAMEPLAY_BENCH', idx)
        self.assertLessEqual(max(idx.values()), size - 1)


if __name__ == '__main__':
    unittest.main()
