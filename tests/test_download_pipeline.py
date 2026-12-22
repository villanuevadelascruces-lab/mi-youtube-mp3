"""Integración local de yt-dlp y FFmpeg con medio sintético; no usa Internet."""

import http.server
import importlib.util
import os
import socketserver
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path

import yt2mp3


@unittest.skipUnless(yt2mp3.ffmpeg_available() and importlib.util.find_spec("yt_dlp"),
                     "La prueba local requiere FFmpeg y yt-dlp en el intérprete de pruebas")
class LocalDownloadPipelineTests(unittest.TestCase):
    def test_synthetic_media_is_converted_and_reports_progress(self):
        ffmpeg_name = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
        ffmpeg_dir = yt2mp3.find_ffmpeg_dir()
        ffmpeg = str(Path(ffmpeg_dir) / ffmpeg_name) if ffmpeg_dir else ffmpeg_name
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source"
            output = root / "output"
            source.mkdir()
            media = source / "synthetic.mp4"
            subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
                            "color=c=black:s=320x240:d=5:r=15", "-f", "lavfi", "-i",
                            "sine=frequency=440:duration=5", "-shortest", "-c:v", "libx264",
                            "-c:a", "aac", str(media)], check=True)

            class Handler(http.server.SimpleHTTPRequestHandler):
                def __init__(self, *args, **kwargs):
                    super().__init__(*args, directory=str(source), **kwargs)

                def log_message(self, *_args):
                    pass

            server = socketserver.TCPServer(("127.0.0.1", 0), Handler)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            progress = []
            output_lines = []
            try:
                url = f"http://127.0.0.1:{server.server_address[1]}/synthetic.mp4"
                ok = yt2mp3.download_video(url, output, no_playlist=True,
                                           progress_callback=lambda percent, line: (progress.append(percent) if percent is not None else None, output_lines.append(line)))
            finally:
                server.shutdown()
                server.server_close()

            mp3_files = list(output.glob("*.mp3"))
            self.assertTrue(ok, "\n".join(output_lines))
            self.assertEqual(len(mp3_files), 1)
            self.assertGreater(mp3_files[0].stat().st_size, 0)
            self.assertTrue(progress)
            self.assertAlmostEqual(max(progress), 100.0, delta=0.1)


if __name__ == "__main__":
    unittest.main()
