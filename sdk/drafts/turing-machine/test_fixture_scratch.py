"""The emulator-only upload workspace must not overlap the linked base."""
import unittest
from emulator_test import fixture_scratch


class ScratchBounds(unittest.TestCase):
    def test_grown_base_has_room_before_emulator_map_end(self):
        self.assertEqual(fixture_scratch({
            'arena_base': 0x411dade0,
            'core:RESERVE_HI': 0x41495de0,
            'set': 0x40f95540,
        }), 0x41f00000)

    def test_rejects_a_base_whose_possible_reservation_reaches_scratch(self):
        with self.assertRaises(AssertionError):
            fixture_scratch({'arena_base': 0x41f00001})
        with self.assertRaises(AssertionError):
            fixture_scratch({'arena_base': 0x411dade0, 'core:RESERVE_HI': 0x41f00001})

    def test_rejects_any_linked_symbol_inside_scratch(self):
        with self.assertRaises(AssertionError):
            fixture_scratch({'arena_base': 0x411dade0, 'other': 0x41f80000})


if __name__ == '__main__':
    unittest.main()
