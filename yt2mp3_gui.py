#!/usr/bin/env python3
"""Interfaz gráfica de escritorio para YT2MP3."""

from __future__ import annotations

import json
import queue
import re
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import yt2mp3

CONFIG_PATH = Path.home() / ".yt2mp3" / "settings.json"
PALETTES = {
    "light": {"root": "#c4c6bc", "app": "#e4dfd1", "header": "#8fa8a1", "panel": "#d1d1c5",
              "field": "#eee9dc", "settings": "#c8d2c8", "text": "#202c2b", "muted": "#465754",
              "line": "#9aa9a0", "accent": "#075b58", "success": "#246343", "progress": "#b87333"},
    "dark": {"root": "#101716", "app": "#1c2524", "header": "#263330", "panel": "#222d2b",
             "field": "#252524", "settings": "#303a37", "text": "#f0e9dc", "muted": "#c0b9ab",
             "line": "#4a5550", "accent": "#e18a3b", "success": "#83c6a0", "progress": "#f09a45"},
}


def load_settings() -> dict:
    try:
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_settings(settings: dict) -> None:
    try:
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_text(json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass


def extract_youtube_urls(text: str) -> list[str]:
    urls = re.findall(r"https?://(?:www\.)?(?:youtube\.com|youtu\.be)/[^\s<>\"']+", text, flags=re.IGNORECASE)
    return [url.rstrip(".,);]") for url in urls]


def read_clipboard_text() -> str:
    """Lee texto del portapapeles de Windows sin depender de Tk clipboard ownership."""
    import sys
    if sys.platform != "win32":
        return ""
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.OpenClipboard.restype = wintypes.BOOL
    user32.GetClipboardData.argtypes = [wintypes.UINT]
    user32.GetClipboardData.restype = wintypes.HANDLE
    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalUnlock.restype = wintypes.BOOL
    user32.CloseClipboard.restype = wintypes.BOOL
    if not user32.OpenClipboard(None):
        return ""
    try:
        handle = user32.GetClipboardData(13)  # CF_UNICODETEXT
        if not handle:
            return ""
        pointer = kernel32.GlobalLock(handle)
        if not pointer:
            return ""
        try:
            return ctypes.wstring_at(pointer)
        finally:
            kernel32.GlobalUnlock(handle)
    finally:
        user32.CloseClipboard()


class YT2MP3App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("YT2MP3 · Descargas de audio")
        self.geometry("920x700")
        self.minsize(680, 560)
        self.events: queue.Queue = queue.Queue()
        self.cancel_event = threading.Event()
        self.worker: threading.Thread | None = None
        settings = load_settings()
        self.theme = tk.StringVar(value="Noche · petróleo y cobre" if settings.get("theme") == "dark" else "Día · petróleo y cobre")
        self.output_dir = tk.StringVar(value=settings.get("output_dir", str(yt2mp3.BASE_DIR / "Música descargada")))
        self.quality = tk.StringVar(value=settings.get("quality", "192"))
        self.playlists = tk.BooleanVar(value=settings.get("playlists", False))
        self.clipboard_watch = tk.BooleanVar(value=settings.get("clipboard_watch", True))
        self._last_clipboard = ""
        self._build()
        self.apply_theme()
        self._poll_after = self.after(120, self._poll_events)
        self._clipboard_after = self.after(700, self._check_clipboard)
        self.protocol("WM_DELETE_WINDOW", self._close)

    def _build(self) -> None:
        self.header = tk.Frame(self, padx=22, pady=16)
        self.header.pack(fill="x")
        self.brand = tk.Label(self.header, text="YT2MP3", font=("Segoe UI", 18, "bold"))
        self.brand.pack(side="left")
        self.theme_label = tk.Label(self.header, text="Apariencia")
        self.theme_label.pack(side="right", padx=(14, 4))
        self.theme_combo = ttk.Combobox(self.header, textvariable=self.theme,
                                        values=("Día · petróleo y cobre", "Noche · petróleo y cobre"),
                                        state="readonly", width=25)
        self.theme_combo.pack(side="right")
        self.theme_combo.bind("<<ComboboxSelected>>", self._theme_changed)
        self.terminal_button = tk.Button(self.header, text="Abrir terminal", command=self.open_terminal,
                                         font=("Segoe UI", 9, "bold"), padx=12, pady=7,
                                         relief="flat", cursor="hand2", bd=0)
        self.terminal_button.pack(side="right", padx=(0, 20), ipady=1)

        self.content = tk.Frame(self, padx=24, pady=18)
        self.content.pack(fill="both", expand=True)
        self.title_label = tk.Label(self.content, text="Prepara tu descarga", font=("Segoe UI", 17, "bold"))
        self.title_label.pack(anchor="w")
        self.subtitle = tk.Label(self.content, text="Añade enlaces, elige dónde guardar los archivos y revisa el progreso.")
        self.subtitle.pack(anchor="w", pady=(2, 16))

        self.url_label = tk.Label(self.content, text="Enlaces de YouTube", font=("Segoe UI", 10, "bold"))
        self.url_label.pack(anchor="w")
        self.urls = tk.Text(self.content, height=5, wrap="word", font=("Consolas", 10), relief="solid", bd=1)
        self.urls.pack(fill="x", pady=(5, 14))

        self.folder_label = tk.Label(self.content, text="Guardar en", font=("Segoe UI", 10, "bold"))
        self.folder_label.pack(anchor="w")
        folder_row = tk.Frame(self.content)
        folder_row.pack(fill="x", pady=(5, 12))
        self.folder_entry = ttk.Entry(folder_row, textvariable=self.output_dir)
        self.folder_entry.pack(side="left", fill="x", expand=True, ipady=5)
        self.browse_button = ttk.Button(folder_row, text="Elegir carpeta…", command=self._browse)
        self.browse_button.pack(side="left", padx=(8, 0), ipady=3)

        self.settings_panel = tk.Frame(self.content, padx=12, pady=10)
        self.settings_panel.pack(fill="x", pady=(0, 14))
        self.quality_label = tk.Label(self.settings_panel, text="Calidad MP3")
        self.quality_label.pack(side="left")
        self.quality_combo = ttk.Combobox(self.settings_panel, textvariable=self.quality,
                                          values=("128", "192", "256", "320"), state="readonly", width=8)
        self.quality_combo.pack(side="left", padx=(8, 18))
        self.playlist_check = tk.Checkbutton(self.settings_panel, text="Incluir listas completas", variable=self.playlists)
        self.playlist_check.pack(side="left")
        self.clipboard_check = tk.Checkbutton(self.settings_panel, text="Añadir enlaces copiados y traer ventana al frente",
                                              variable=self.clipboard_watch, command=self._clipboard_setting_changed)
        self.clipboard_check.pack(side="left", padx=(18, 0))
        self.paste_button = ttk.Button(self.settings_panel, text="Pegar ahora", command=self.paste_clipboard_now)
        self.paste_button.pack(side="right")

        actions = tk.Frame(self.content)
        actions.pack(fill="x", pady=(0, 16))
        self.start_button = tk.Button(actions, text="Iniciar descarga", command=self.start_downloads,
                                      font=("Segoe UI", 10, "bold"), padx=14, pady=9, relief="flat")
        self.start_button.pack(side="left")
        self.cancel_button = ttk.Button(actions, text="Cancelar", command=self.cancel_downloads, state="disabled")
        self.cancel_button.pack(side="left", padx=8, ipady=4)
        self.ffmpeg_label = tk.Label(actions, text="● FFmpeg disponible" if yt2mp3.ffmpeg_available() else "● FFmpeg no encontrado")
        self.ffmpeg_label.pack(side="right")

        self.status_panel = tk.Frame(self.content, padx=12, pady=10)
        self.status_panel.pack(fill="both", expand=True)
        self.status_title = tk.Label(self.status_panel, text="Actividad", font=("Segoe UI", 11, "bold"))
        self.status_title.pack(anchor="w")
        self.results = ttk.Treeview(self.status_panel, columns=("state", "progress"), show="tree headings", height=8)
        self.results.heading("#0", text="Elemento")
        self.results.heading("state", text="Estado")
        self.results.heading("progress", text="Progreso")
        self.results.column("#0", width=520)
        self.results.column("state", width=150, anchor="center")
        self.results.column("progress", width=100, anchor="center")
        self.results.pack(fill="both", expand=True, pady=(8, 8))
        summary_row = tk.Frame(self.status_panel)
        summary_row.pack(fill="x")
        self.summary = tk.Label(summary_row, text="Listo para añadir enlaces.", anchor="w")
        self.summary.pack(side="left", fill="x", expand=True)
        self.open_folder_button = ttk.Button(summary_row, text="Abrir carpeta", command=self.open_output_folder)
        self.open_folder_button.pack(side="right")

    def apply_theme(self) -> None:
        colors = PALETTES[self._theme_key()]
        self.configure(bg=colors["root"])
        for widget in (self.header, self.content):
            widget.configure(bg=colors["app"])
        self.header.configure(bg=colors["header"])
        self.status_panel.configure(bg=colors["panel"])
        self.settings_panel.configure(bg=colors["settings"])
        for widget in (self.brand, self.title_label, self.status_title):
            widget.configure(bg=colors["header"] if widget is self.brand else colors["app"], fg=colors["text"])
        for widget in (self.theme_label, self.subtitle, self.url_label, self.folder_label,
                       self.quality_label, self.summary):
            parent_color = colors["settings"] if widget is self.quality_label else colors["app"]
            widget.configure(bg=parent_color, fg=colors["muted"] if widget in (self.subtitle, self.theme_label, self.summary) else colors["text"])
        terminal_bg = colors["settings"] if self._theme_key() == "light" else colors["panel"]
        self.terminal_button.configure(text="Abrir terminal", bg=terminal_bg, fg=colors["text"],
                                       activebackground=colors["accent"], activeforeground="white",
                                       highlightthickness=1, highlightbackground=colors["line"])
        self.ffmpeg_label.configure(bg=colors["app"], fg=colors["success"] if yt2mp3.ffmpeg_available() else colors["accent"])
        self.urls.configure(bg=colors["field"], fg=colors["text"], insertbackground=colors["text"],
                            selectbackground=colors["accent"], highlightbackground=colors["line"])
        self.playlist_check.configure(bg=colors["settings"], fg=colors["text"], selectcolor=colors["field"], activebackground=colors["settings"])
        self.clipboard_check.configure(bg=colors["settings"], fg=colors["text"], selectcolor=colors["field"], activebackground=colors["settings"])
        self.start_button.configure(bg=colors["accent"], fg="white", activebackground=colors["progress"], activeforeground="white")
        style = ttk.Style(self)
        style.configure("Treeview", background=colors["field"], fieldbackground=colors["field"], foreground=colors["text"], rowheight=30)
        style.configure("Treeview.Heading", background=colors["settings"], foreground=colors["text"])
        self._persist()

    def _clipboard_setting_changed(self) -> None:
        if self.clipboard_watch.get():
            self.paste_clipboard_now()
        else:
            self.summary.configure(text="Pegado automático desactivado.")
        self._persist()

    def paste_clipboard_now(self) -> None:
        self._read_clipboard_and_add(show_empty=True)

    def _read_clipboard_and_add(self, show_empty: bool = False) -> None:
        value = read_clipboard_text().strip()
        if not value:
            try:
                value = self.clipboard_get().strip()
            except tk.TclError:
                value = ""
        if not value:
            if show_empty:
                self.summary.configure(text="El portapapeles está vacío o no contiene texto.")
            return
        if value == self._last_clipboard:
            if show_empty and not extract_youtube_urls(value):
                self.summary.configure(text="El portapapeles no contiene un enlace de YouTube.")
            return
        self._last_clipboard = value
        urls = extract_youtube_urls(value)
        current = self.urls.get("1.0", "end")
        new_urls = [url for url in urls if url not in current]
        if not new_urls:
            if show_empty:
                self.summary.configure(text="No se encontró un enlace nuevo de YouTube en el portapapeles.")
            return
        self.urls.insert("end", "\n".join(new_urls) + "\n")
        self._bring_to_front()
        self.summary.configure(text=f"Añadido(s) {len(new_urls)} enlace(s) copiado(s).")

    def _bring_to_front(self) -> None:
        self.deiconify()
        try:
            self.update_idletasks()
            self.attributes("-topmost", True)
            self.lift()
            self.focus_force()
            if self.tk.call("tk", "windowingsystem") == "win32":
                import ctypes
                hwnd = self.winfo_id()
                user32 = ctypes.windll.user32
                user32.AllowSetForegroundWindow(0xFFFFFFFF)
                user32.ShowWindow(hwnd, 9)
                user32.BringWindowToTop(hwnd)
                user32.SetForegroundWindow(hwnd)
            self.after(1200, lambda: self.attributes("-topmost", False))
        except (tk.TclError, AttributeError, OSError):
            pass

    def _check_clipboard(self) -> None:
        if self.clipboard_watch.get():
            self._read_clipboard_and_add()
        self._clipboard_after = self.after(700, self._check_clipboard)

    def _theme_key(self) -> str:
        return "dark" if self.theme.get().startswith("Noche") else "light"

    def _theme_changed(self, _event=None) -> None:
        self.apply_theme()

    def open_terminal(self) -> None:
        import subprocess
        import sys

        if sys.platform == "win32":
            subprocess.Popen(["cmd.exe", "/d", "/k", "call yt2mp3.bat"], cwd=yt2mp3.BASE_DIR,
                             creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
        else:
            messagebox.showinfo("Modo terminal", "Inicia `python yt2mp3.py` desde una terminal en la carpeta de la aplicación.", parent=self)

    def _browse(self) -> None:
        chosen = filedialog.askdirectory(initialdir=self.output_dir.get() or str(Path.home()))
        if chosen:
            self.output_dir.set(chosen)
            self._persist()

    def open_output_folder(self) -> None:
        destination = Path(self.output_dir.get()).expanduser()
        if not destination.is_dir():
            messagebox.showinfo("Carpeta no disponible", "La carpeta todavía no existe. Se creará al iniciar una descarga.", parent=self)
            return
        import os
        import subprocess
        import sys
        try:
            if sys.platform == "win32":
                os.startfile(destination)  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(destination)])
            else:
                subprocess.Popen(["xdg-open", str(destination)])
        except OSError as exc:
            messagebox.showerror("No se pudo abrir", f"No pude abrir la carpeta:\n{exc}", parent=self)

    def _persist(self) -> None:
        save_settings({"theme": self._theme_key(), "output_dir": self.output_dir.get(),
                       "quality": self.quality.get(), "playlists": self.playlists.get(),
                       "clipboard_watch": self.clipboard_watch.get()})

    def start_downloads(self) -> None:
        if self.worker and self.worker.is_alive():
            return
        urls = [line.strip() for line in self.urls.get("1.0", "end").splitlines() if line.strip()]
        if not urls:
            messagebox.showwarning("Faltan enlaces", "Añade al menos una URL, una por línea.", parent=self)
            self.urls.focus_set()
            return
        destination = Path(self.output_dir.get()).expanduser()
        if not destination.exists() and not messagebox.askyesno("Crear carpeta", f"Se creará esta carpeta:\n{destination}\n\n¿Continuar?", parent=self):
            return
        self._persist()
        self.results.delete(*self.results.get_children())
        for index, url in enumerate(urls):
            self.results.insert("", "end", iid=f"job-{index}", text=url, values=("En cola",))
        self.cancel_event.clear()
        self.start_button.configure(state="disabled")
        self.cancel_button.configure(state="normal")
        self.summary.configure(text=f"Preparando {len(urls)} elemento(s)…")
        quality = self.quality.get()
        playlists = self.playlists.get()
        self.worker = threading.Thread(target=self._run_queue, args=(urls, destination, quality, playlists), daemon=True)
        self.worker.start()

    def _run_queue(self, urls: list[str], destination: Path, quality: str, playlists: bool) -> None:
        succeeded = 0
        total = len(urls)
        for index, url in enumerate(urls):
            if self.cancel_event.is_set():
                self.events.put(("state", index, "Cancelado"))
                continue
            self.events.put(("state", index, "Descargando…"))
            no_playlist = not yt2mp3.is_playlist_url(url) or not playlists

            def progress(percent, _line):
                self.events.put(("progress", index, percent))

            ok = yt2mp3.download_video(url, destination, no_playlist=no_playlist,
                                       quality=quality, playlist_items=playlists,
                                       cancel_event=self.cancel_event, progress_callback=progress)
            succeeded += int(ok)
            self.events.put(("state", index, "Completado" if ok else ("Cancelado" if self.cancel_event.is_set() else "Error"), 100 if ok else None))
        self.events.put(("done", succeeded, total))

    def cancel_downloads(self) -> None:
        if self.worker and self.worker.is_alive() and messagebox.askyesno("Cancelar cola", "¿Quieres detener la descarga actual y cancelar los siguientes elementos?", parent=self):
            self.cancel_event.set()
            self.summary.configure(text="Cancelando…")

    def _poll_events(self, reschedule: bool = True) -> None:
        try:
            while True:
                event = self.events.get_nowait()
                if event[0] == "state":
                    _, index, state, *progress = event
                    item_id = f"job-{index}"
                    if self.results.exists(item_id):
                        self.results.set(item_id, "state", state)
                        if progress and progress[0] is not None:
                            self.results.set(item_id, "progress", f"{progress[0]:.0f}%")
                elif event[0] == "progress":
                    _, index, percent = event
                    item_id = f"job-{index}"
                    if self.results.exists(item_id) and percent is not None:
                        self.results.set(item_id, "progress", f"{percent:.0f}%")
                else:
                    _, succeeded, total = event
                    self.start_button.configure(state="normal")
                    self.cancel_button.configure(state="disabled")
                    self.summary.configure(text=f"Finalizado: {succeeded} de {total} elemento(s) completados.")
        except queue.Empty:
            pass
        if reschedule:
            self._poll_after = self.after(120, self._poll_events)

    def _cancel_scheduled_callbacks(self) -> None:
        for callback_id in (getattr(self, "_poll_after", None), getattr(self, "_clipboard_after", None)):
            if callback_id:
                try:
                    self.after_cancel(callback_id)
                except tk.TclError:
                    pass

    def _close(self) -> None:
        if self.worker and self.worker.is_alive():
            if not messagebox.askyesno("Descarga en curso", "La descarga sigue activa. ¿Cancelar y cerrar?", parent=self):
                return
            self.cancel_event.set()
        self._cancel_scheduled_callbacks()
        self.destroy()


if __name__ == "__main__":
    YT2MP3App().mainloop()
