import tempfile
import unittest
from pathlib import Path

from proton_drive_photos_downloader.config import (
    DEFAULT_REMOTE_DEBUG_PORT,
    DEFAULT_TIMEOUTS,
    RuntimePaths,
    build_runtime_paths,
)


class RuntimePathsTests(unittest.TestCase):
    def test_build_runtime_paths_resolves_standard_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            paths = build_runtime_paths(Path(tmpdir))

        self.assertIsInstance(paths, RuntimePaths)
        self.assertTrue(paths.output_dir.is_absolute())
        self.assertEqual(paths.download_dir, paths.output_dir / "downloads")
        self.assertEqual(paths.progress_csv, paths.output_dir / "download_progress.csv")
        self.assertEqual(paths.log_file, paths.output_dir / "downloader.log")

    def test_build_runtime_paths_expands_user_home(self):
        home = Path.home()
        paths = build_runtime_paths(Path("~") / "proton-photos")

        self.assertEqual(paths.output_dir, (home / "proton-photos").resolve())

    def test_default_settings_remain_public_and_stable(self):
        self.assertEqual(DEFAULT_REMOTE_DEBUG_PORT, 9222)
        self.assertEqual(DEFAULT_TIMEOUTS.packaging_timeout, 900)
        self.assertEqual(DEFAULT_TIMEOUTS.poll_interval, 60)
        self.assertEqual(DEFAULT_TIMEOUTS.download_start_timeout, 120)
        self.assertEqual(DEFAULT_TIMEOUTS.start_poll_interval, 2)
