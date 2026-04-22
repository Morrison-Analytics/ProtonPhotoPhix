import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from proton_drive_photos_downloader.cli import build_argument_parser, build_config, main


class CliParserTests(unittest.TestCase):
    def test_argument_parser_reads_common_options(self):
        parser = build_argument_parser()

        args = parser.parse_args(["--fresh", "--port", "9333", "--output-dir", "exports", "--verbose"])

        self.assertTrue(args.fresh)
        self.assertTrue(args.verbose)
        self.assertEqual(args.port, 9333)
        self.assertEqual(args.output_dir, Path("exports"))

    def test_build_config_creates_runtime_paths_from_output_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            config = build_config(Path(tmpdir), port=9444)

        self.assertEqual(config.remote_debug_port, 9444)
        self.assertEqual(config.paths.download_dir, config.paths.output_dir / "downloads")
        self.assertEqual(config.paths.progress_csv, config.paths.output_dir / "download_progress.csv")


class CliMainTests(unittest.TestCase):
    @patch("proton_drive_photos_downloader.cli.log_startup_context")
    @patch("proton_drive_photos_downloader.cli.setup_logging")
    @patch("proton_drive_photos_downloader.cli.ProtonPhotoDownloader")
    @patch("proton_drive_photos_downloader.cli.ProtonPhotosBrowser")
    def test_main_connect_mode_runs_downloader(
        self,
        browser_cls,
        downloader_cls,
        _setup_logging,
        _log_startup_context,
    ):
        with tempfile.TemporaryDirectory() as tmpdir:
            exit_code = main(["--port", "9555", "--output-dir", tmpdir])

        browser_cls.return_value.connect.assert_called_once_with(port=9555)
        downloader_cls.return_value.run.assert_called_once_with()
        self.assertEqual(exit_code, 0)

    @patch("proton_drive_photos_downloader.cli.log_startup_context")
    @patch("proton_drive_photos_downloader.cli.setup_logging")
    @patch("proton_drive_photos_downloader.cli.ProtonPhotoDownloader")
    @patch("proton_drive_photos_downloader.cli.ProtonPhotosBrowser")
    def test_main_fresh_mode_launches_browser_before_running(
        self,
        browser_cls,
        downloader_cls,
        _setup_logging,
        _log_startup_context,
    ):
        with tempfile.TemporaryDirectory() as tmpdir:
            exit_code = main(["--fresh", "--output-dir", tmpdir])

        browser_cls.return_value.launch_fresh.assert_called_once_with()
        browser_cls.return_value.connect.assert_not_called()
        downloader_cls.return_value.run.assert_called_once_with()
        self.assertEqual(exit_code, 0)

    @patch("proton_drive_photos_downloader.cli.log_startup_context")
    @patch("proton_drive_photos_downloader.cli.setup_logging")
    @patch("proton_drive_photos_downloader.cli.ProtonPhotoDownloader")
    @patch("proton_drive_photos_downloader.cli.ProtonPhotosBrowser")
    def test_main_returns_one_on_keyboard_interrupt(
        self,
        browser_cls,
        downloader_cls,
        _setup_logging,
        _log_startup_context,
    ):
        browser_cls.return_value.connect.side_effect = KeyboardInterrupt()

        with tempfile.TemporaryDirectory() as tmpdir:
            exit_code = main(["--output-dir", tmpdir])

        downloader_cls.return_value.run.assert_not_called()
        self.assertEqual(exit_code, 1)
