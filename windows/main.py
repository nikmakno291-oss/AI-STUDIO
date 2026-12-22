"""AI STUDIO — Windows desktop model library.

Downloads GGUF files inside the app. No console window is required.
Local model inference is intentionally not advertised until llama.cpp is integrated.
"""
from __future__ import annotations

import os
import queue
import threading
import urllib.request
from pathlib import Path
import tkinter as tk
from tkinter import messagebox

MODELS = [
    {
        "name": "Qwen 2.5 0.5B Instruct",
        "details": "Очень компактная модель · GGUF Q4_K_M · ориентир 400 МБ",
        "filename": "qwen2.5-0.5b-instruct-q4_k_m.gguf",
        "url": "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf",
    },
    {
        "name": "SmolLM2 360M Instruct",
        "details": "Лёгкая модель · GGUF Q4_K_M · ориентир 250 МБ",
        "filename": "smollm2-360m-instruct-q4_k_m.gguf",
        "url": "https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct-GGUF/resolve/main/smollm2-360m-instruct-q4_k_m.gguf",
    },
]

BG = "#101225"
PANEL = "#20213b"
TEXT = "#f5f4ff"
MUTED = "#aaa9c4"
ACCENT = "#9181ff"
CYAN = "#65d8e8"
MODEL_DIR = Path.home() / "AI-STUDIO" / "models"


class StudioApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("AI STUDIO")
        self.root.geometry("760x590")
        self.root.minsize(650, 500)
        self.root.configure(bg=BG)
        self.events: queue.Queue = queue.Queue()
        self.busy: set[str] = set()
        self.status = tk.StringVar(value="Библиотека моделей готова")
        self._build()
        self.refresh()
        self.root.after(100, self.process_events)

    def _build(self):
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=28, pady=(24, 8))
        tk.Label(header, text="AI STUDIO", bg=BG, fg=TEXT,
                 font=("Segoe UI", 27, "bold")).pack(anchor="w")
        tk.Label(header, text="Локальная библиотека моделей",
                 bg=BG, fg=MUTED, font=("Segoe UI", 11)).pack(anchor="w")

        nav = tk.Frame(self.root, bg=BG)
        nav.pack(fill="x", padx=28, pady=(12, 8))
        tk.Label(nav, text="МОДЕЛИ", bg=BG, fg=CYAN,
                 font=("Segoe UI", 10, "bold")).pack(side="left")
        tk.Button(nav, text="Открыть папку", command=self.open_folder,
                  bg="#343454", fg=TEXT, relief="flat", padx=12, pady=7,
                  activebackground="#454568").pack(side="right")

        self.cards = tk.Frame(self.root, bg=BG)
        self.cards.pack(fill="both", expand=True, padx=24, pady=8)

        footer = tk.Frame(self.root, bg=PANEL, padx=16, pady=12)
        footer.pack(fill="x", side="bottom", padx=24, pady=20)
        tk.Label(footer, textvariable=self.status, bg=PANEL, fg=CYAN,
                 font=("Segoe UI", 10), wraplength=650,
                 justify="left").pack(anchor="w")
        tk.Label(footer,
                 text="Офлайн-запуск моделей появится после подключения движка llama.cpp.",
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 9),
                 wraplength=650).pack(anchor="w", pady=(5, 0))

    def refresh(self):
        for child in self.cards.winfo_children():
            child.destroy()
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        for model in MODELS:
            path = MODEL_DIR / model["filename"]
            downloaded = path.is_file() and path.stat().st_size > 0
            card = tk.Frame(self.cards, bg=PANEL, padx=18, pady=15)
            card.pack(fill="x", pady=7)
            left = tk.Frame(card, bg=PANEL)
            left.pack(side="left", fill="both", expand=True)
            tk.Label(left, text=model["name"], bg=PANEL, fg=TEXT,
                     font=("Segoe UI", 12, "bold")).pack(anchor="w")
            tk.Label(left, text=model["details"], bg=PANEL, fg=MUTED,
                     font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 0))
            state = "Скачана" if downloaded else "Не скачана"
            tk.Label(left, text=state, bg=PANEL,
                     fg=CYAN if downloaded else MUTED,
                     font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(7, 0))
            button = tk.Button(
                card, text="Скачано" if downloaded else "Скачать",
                state="disabled" if downloaded or model["filename"] in self.busy else "normal",
                command=lambda item=model: self.start_download(item),
                bg="#4a456d" if downloaded else ACCENT, fg="white",
                relief="flat", padx=16, pady=8,
                activebackground="#a79aff"
            )
            button.pack(side="right", padx=(12, 0))

    def start_download(self, model):
        key = model["filename"]
        if key in self.busy:
            return
        self.busy.add(key)
        self.refresh()
        self.status.set("Подготовка загрузки: " + model["name"])
        threading.Thread(target=self.download_worker, args=(model,), daemon=True).start()

    def download_worker(self, model):
        target = MODEL_DIR / model["filename"]
        temporary = target.with_suffix(target.suffix + ".part")
        try:
            request = urllib.request.Request(
                model["url"], headers={"User-Agent": "AI-STUDIO/0.1"}
            )
            with urllib.request.urlopen(request, timeout=30) as response:
                total = int(response.headers.get("Content-Length") or 0)
                received = 0
                with temporary.open("wb") as output:
                    while True:
                        chunk = response.read(1024 * 256)
                        if not chunk:
                            break
                        output.write(chunk)
                        received += len(chunk)
                        self.events.put(("progress", model["name"], received, total))
            if not temporary.exists() or temporary.stat().st_size == 0:
                raise RuntimeError("Сервер вернул пустой файл")
            temporary.replace(target)
            self.events.put(("done", model["name"], str(target)))
        except Exception as exc:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass
            self.events.put(("error", model["name"], str(exc)))
        finally:
            self.events.put(("unlock", key_name(model)))

    def process_events(self):
        try:
            while True:
                event = self.events.get_nowait()
                kind = event[0]
                if kind == "progress":
                    _, name, received, total = event
                    mb = received / 1024 / 1024
                    if total:
                        percent = received * 100 / total
                        self.status.set(f"{name}: {percent:.0f}% · {mb:.1f} МБ")
                    else:
                        self.status.set(f"{name}: загружено {mb:.1f} МБ")
                elif kind == "done":
                    _, name, path = event
                    self.status.set(f"Готово: {name}")
                    self.refresh()
                elif kind == "error":
                    _, name, error = event
                    self.status.set(f"Ошибка загрузки: {name}")
                    messagebox.showerror("AI STUDIO — ошибка загрузки", error)
                elif kind == "unlock":
                    self.busy.discard(event[1])
                    self.refresh()
        except queue.Empty:
            pass
        self.root.after(100, self.process_events)

    def open_folder(self):
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(MODEL_DIR)
        except OSError as exc:
            messagebox.showerror("AI STUDIO", str(exc))


def key_name(model):
    return model["filename"]


if __name__ == "__main__":
    app_root = tk.Tk()
    StudioApp(app_root)
    app_root.mainloop()
