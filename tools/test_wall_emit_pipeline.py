#!/usr/bin/env python3
"""Guard the machine-code patcher's exact-layout contract."""
import unittest
from wall_emit_pipeline_ab import patch


class PipelinePatch(unittest.TestCase):
    def fixture(self):
        pixel=bytes.fromhex('604340292099017c345c221032bc')
        return bytes(64)+pixel*4+bytes.fromhex('47108be1')+bytes(64)

    def test_roundtrip_preserves_every_other_byte(self):
        source=self.fixture();candidate,metadata=patch(source,'candidate')
        self.assertEqual(metadata['patch_offset'],118)
        self.assertEqual(candidate[118:124],bytes.fromhex('47108fe232bc'))
        self.assertEqual(candidate[:118],source[:118])
        self.assertEqual(candidate[124:],source[124:])
        self.assertEqual(patch(candidate,'reference')[0],source)
        self.assertEqual(patch(candidate,'candidate')[0],candidate)

    def test_wrong_branch_target_is_rejected(self):
        source=bytearray(self.fixture());source[123]=0xe0
        with self.assertRaises(ValueError):patch(source,'candidate')

    def test_multiple_kernels_are_rejected(self):
        source=self.fixture()
        with self.assertRaises(ValueError):patch(source+source,'candidate')


if __name__=='__main__':unittest.main()
