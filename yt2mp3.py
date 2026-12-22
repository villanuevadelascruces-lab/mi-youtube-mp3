#!/usr/bin/env python3
"""Descargador local de contenido de YouTube a MP3 mediante yt-dlp y FFmpeg."""

from __future__ import annotations

import concurrent.futures
import queue
import re
import os
import shutil
import sys
import subprocess
import threading
from pathlib import Path
from urllib.parse import parse_qs, urlparse

BASE_DIR = Path(__file__).resolve().parent
MAX_WORKERS = 4


def find_ffmpeg_dir() -> str | None:
    """Devuelve la carpeta local de FFmpeg, si existe."""
    for candidate in (BASE_DIR / "ffmpeg" / "bin", BASE_DIR / "ffmpeg"):
        if (candidate / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")).is_file():
            return str(candidate)
    return None


def ffmpeg_available() -> bool:
    return bool(find_ffmpeg_dir()) or shutil.which("ffmpeg") is not None


def is_playlist_url(url: str) -> bool:
    parsed = urlparse(url)
    return "list" in parse_qs(parsed.query)


def build_download_command(url: str, output_dir: str | Path = ".", no_playlist: bool = False,
                          quality: str = "192", playlist_items: bool = True) -> list[str]:
    output_path = Path(output_dir).expanduser().resolve()
    cmd = [sys.executable, "-m", "yt_dlp", "--extract-audio", "--audio-format", "mp3",
           "--audio-quality", quality, "--windows-filenames", "--trim-filenames", "180",
           "--output", str(output_path / "%(title)s [%(id)s].%(ext)s"), "--ignore-errors"]
    if no_playlist or not playlist_items:
        cmd.append("--no-playlist")
    cmd.append(url)
    return cmd


def download_video(url: str, output_dir: str | Path = ".", no_playlist: bool = False,
                   quality: str = "192", playlist_items: bool = True,
                   cancel_event: threading.Event | None = None,
                   progress_callback=None) -> bool:
    """Descarga un elemento; yt-dlp trata cada entrada fallida sin ocultar el estado final."""
    output_path = Path(output_dir).expanduser().resolve()
    try:
        output_path.mkdir(parents=True, exist_ok=True)
        cmd = build_download_command(url, output_path, no_playlist, quality, playlist_items)
        cmd.insert(cmd.index("--ignore-errors"), "--newline")

        env = os.environ.copy()
        ffmpeg_dir = find_ffmpeg_dir()
        if ffmpeg_dir:
            env["PATH"] = ffmpeg_dir + os.pathsep + env.get("PATH", "")
        process = subprocess.Popen(cmd, cwd=BASE_DIR, env=env, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        output_lines: queue.Queue[str | None] = queue.Queue()

        def read_output() -> None:
            try:
                for line in process.stdout:
                    output_lines.put(line.rstrip())
            finally:
                process.stdout.close()
                output_lines.put(None)

        reader = threading.Thread(target=read_output, daemon=True)
        reader.start()
        stream_done = False
        while process.poll() is None or not stream_done:
            try:
                line = output_lines.get(timeout=0.15)
                if line is None:
                    stream_done = True
                elif progress_callback:
                    match = re.search(r"(\d+(?:\.\d+)?)%", line)
                    progress_callback(float(match.group(1)) if match else None, line)
            except queue.Empty:
                pass
            if cancel_event and cancel_event.is_set() and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
        reader.join(timeout=1)
        return process.returncode == 0
    except (OSError, ValueError) as exc:
        print(f"No se pudo iniciar la descarga: {exc}", file=sys.stderr)
        return False


def prompt(message: str, default: str = "") -> str:
    try:
        return input(message).strip()
    except EOFError:
        return default


def main() -> int:
    print("=" * 46)
    print("       YT2MP3 · DESCARGA Y CONVERSIÓN")
    print("=" * 46)
    if not ffmpeg_available():
        print("Aviso: no se encontró FFmpeg. Instala FFmpeg o ejecuta instalar.bat.")

    output_dir = Path(prompt("Carpeta de salida (Enter = Música descargada): ") or BASE_DIR / "Música descargada").expanduser()
    while True:
        print(f"\nDestino: {output_dir.resolve()}")
        print("Pega una URL por línea. Pulsa Enter en una línea vacía para continuar; Ctrl+C para salir.\n")
        urls: list[str] = []
        while value := prompt("URL: "):
            urls.extend(value.split())
        if not urls:
            print("No se introdujeron URLs.")
            if not sys.stdin.isatty():
                return 0
            continue

        items: list[tuple[str, bool]] = []
        for url in urls:
            no_playlist = not is_playlist_url(url)
            if "v=" in url and is_playlist_url(url):
                choice = prompt(
                    f"\nEl enlace contiene una canción y una lista: {url}\n"
                    "[1] Descargar solo esta canción como un archivo MP3\n"
                    "[2] Descargar la lista completa como archivos MP3\n"
                    "Elige [1/2] (1): ", "1"
                )
                no_playlist = choice != "2"
            items.append((url, no_playlist))

        success = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            futures = {executor.submit(download_video, url, output_dir, no_playlist): url for url, no_playlist in items}
            for future in concurrent.futures.as_completed(futures):
                url = futures[future]
                try:
                    ok = future.result()
                except Exception as exc:
                    ok = False
                    print(f"\nError inesperado para {url}: {exc}", file=sys.stderr)
                print(f"{'✓ Completado' if ok else '✗ Fallido'}: {url}")
                success += int(ok)
        print(f"\nResumen: {success}/{len(items)} solicitudes completadas.")
        choice = prompt("\n[1] Más descargas  [2] Cambiar carpeta  [3] Salir (3): ", "3")
        if choice == "2":
            output_dir = Path(prompt("Nueva carpeta (Enter conserva la actual): ") or output_dir).expanduser()
        elif choice != "1":
            return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nOperación cancelada.")
        raise SystemExit(130)
