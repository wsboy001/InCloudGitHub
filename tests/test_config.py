from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_config import load_and_validate  # noqa: E402


class ProjectConfigTests(unittest.TestCase):
    def test_settings_and_sources_load(self) -> None:
        settings, sources = load_and_validate()
        self.assertEqual(settings["project_name"], "InCloudGitHub")
        self.assertLessEqual(settings["max_free_nodes"], 40)
        self.assertIsInstance(sources["sources"], list)

    def test_asia_regions_are_configured(self) -> None:
        settings, _ = load_and_validate()
        self.assertEqual(set(settings["allowed_countries"]), {"JP", "KR", "HK", "SG"})

    def test_warp_parameters_are_configured(self) -> None:
        settings, _ = load_and_validate()
        warp = settings["warp"]
        self.assertEqual(warp["port"], 2408)
        self.assertEqual(warp["mtu"], 1280)
        self.assertEqual(warp["trials_per_endpoint"], 4)
        self.assertEqual(warp["selected_endpoint_count"], 3)


if __name__ == "__main__":
    unittest.main()
