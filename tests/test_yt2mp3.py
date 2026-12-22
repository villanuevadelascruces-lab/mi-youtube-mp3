import os
import io
import time
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yt2mp3
import yt2mp3_gui


class UrlTests(unittest.TestCase):
    def test_detects_playlist_regardless_of_query_order(self):
        self.assertTrue(yt2mp3.is_playlist_url("https://youtube.com/watch?v=abc&list=PL123"))
        self.assertTrue(yt2mp3.is_playlist_url("https://youtube.com/playlist?list=PL123"))
        self.assertFalse(yt2mp3.is_playlist_url("https://youtube.com/watch?v=abc"))

    def test_clipboard_url_extraction_handles_wrapped_urls(self):
        self.assertEqual(
            yt2mp3_gui.extract_youtube_urls("Mira (https://youtu.be/abc123). y también https://www.youtube.com/watch?v=xyz"),
            ["https://youtu.be/abc123", "https://www.youtube.com/watch?v=xyz"],
        )


class DownloadTests(unittest.TestCase):
    def test_download_reports_progress_lines(self):
        with tempfile.TemporaryDirectory() as temp_dir, patch.object(yt2mp3.subprocess, "Popen") as popen:
            popen.return_value.returncode = 0
            popen.return_value.poll.return_value = 0
            popen.return_value.stdout = io.StringIO("[download] 12.5% of 10MiB\n[download] 100% of 10MiB\n")
            observed = []
            ok = yt2mp3.download_video("https://example.test/video", temp_dir,
                                       progress_callback=lambda percent, line: observed.append((percent, line)))
        self.assertTrue(ok)
        self.assertIn(12.5, [percent for percent, _ in observed])
        self.assertIn(100, [percent for percent, _ in observed])


class GuiIntegrationTests(unittest.TestCase):
    def test_progress_events_update_gui_row_and_summary(self):
        app = yt2mp3_gui.YT2MP3App()
        app.withdraw()
        try:
            app.results.insert("", "end", iid="job-0", text="https://youtu.be/example", values=("En cola", ""))

            def fake_download(_url, _destination, **kwargs):
                kwargs["progress_callback"](37.5, "[download] 37.5%")
                kwargs["progress_callback"](100, "[download] 100%")
                return True

            with patch.object(yt2mp3_gui.yt2mp3, "download_video", side_effect=fake_download):
                app._run_queue(["https://youtu.be/example"], Path("."), "192", False)
            app._poll_events(reschedule=False)
            self.assertEqual(app.results.set("job-0", "state"), "Completado")
            self.assertEqual(app.results.set("job-0", "progress"), "100%")
            self.assertIn("1 de 1", app.summary.cget("text"))
        finally:
            app._cancel_scheduled_callbacks()
            app.destroy()

    def test_open_folder_uses_selected_destination(self):
        app = yt2mp3_gui.YT2MP3App()
        app.withdraw()
        try:
            with tempfile.TemporaryDirectory() as temp_dir, patch("os.startfile") as startfile:
                app.output_dir.set(temp_dir)
                app.open_output_folder()
                startfile.assert_called_once_with(Path(temp_dir))
        finally:
            app._cancel_scheduled_callbacks()
            app.destroy()

    def test_command_supports_quality_and_playlist_setting(self):
        command = yt2mp3.build_download_command("https://example.test/playlist?list=x", ".", quality="320", playlist_items=False)
        self.assertIn("320", command)
        self.assertIn("--no-playlist", command)

    def test_builds_safe_command_and_creates_output_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "salida"
            with patch.object(yt2mp3.subprocess, "Popen") as run:
                run.return_value.returncode = 0
                run.return_value.poll.return_value = 0
                self.assertTrue(yt2mp3.download_video("https://example.test/watch?v=a&list=b", target, True))
            self.assertTrue(target.is_dir())
            cmd = run.call_args.args[0]
            self.assertIn("--windows-filenames", cmd)
            self.assertIn("--no-playlist", cmd)
            self.assertIn("https://example.test/watch?v=a&list=b", cmd)

    def test_nonzero_process_result_is_failure(self):
        with tempfile.TemporaryDirectory() as temp_dir, patch.object(yt2mp3.subprocess, "Popen") as run:
            run.return_value.returncode = 1
            run.return_value.poll.return_value = 1
            self.assertFalse(yt2mp3.download_video("https://example.test", temp_dir))

    def test_process_start_error_is_reported_as_failure(self):
        with tempfile.TemporaryDirectory() as temp_dir, patch.object(yt2mp3.subprocess, "Popen", side_effect=OSError("mock")):
            self.assertFalse(yt2mp3.download_video("https://example.test", temp_dir))


if __name__ == "__main__":
    unittest.main()
