"""Offline sanity check using the EXACT conditional shown by the GitHub PR patch.
This is a patch-fragment demonstration, not a historical source execution.
"""
import unittest

class PatchFragmentTest(unittest.TestCase):
    def test_buggy_drops_zero(self):
        shard_identifier = 0
        calls = []
        def selector(x):
            calls.append(x)
            return x
        _ = selector(shard_identifier) if shard_identifier else None
        self.assertEqual(calls, [])

    def test_fixed_preserves_zero(self):
        shard_identifier = 0
        calls = []
        def selector(x):
            calls.append(x)
            return x
        _ = selector(shard_identifier) if shard_identifier is not None else None
        self.assertEqual(calls, [0])

    def test_missing_identifier_skips_selector(self):
        shard_identifier = None
        calls = []
        def selector(x):
            calls.append(x)
            return x
        _ = selector(shard_identifier) if shard_identifier is not None else None
        self.assertEqual(calls, [])

if __name__ == '__main__':
    unittest.main()
