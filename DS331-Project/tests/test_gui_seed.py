import unittest

from gui.interface import _resolve_seed


class TestGuiSeed(unittest.TestCase):
    def test_initial_seed_can_be_selected_and_is_used(self):
        self.assertEqual(_resolve_seed("42", first_run=True), 42)
        self.assertEqual(_resolve_seed("1234", first_run=True), 1234)

    def test_later_runs_generate_fresh_random_seeds(self):
        seeds = [_resolve_seed("42", first_run=False) for _ in range(10)]
        self.assertTrue(all(0 <= seed < 2**32 for seed in seeds))
        self.assertEqual(len(set(seeds)), len(seeds))


if __name__ == "__main__":
    unittest.main()
