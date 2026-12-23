"""AI STUDIO — Windows desktop app with local GGUF inference.

All model downloads and chat interactions stay inside the GUI.
llama-cpp-python runs inference locally; no API key or network is used for chat.
"""
from __future__ import annotations

import json
import os
import queue
import threading
import urllib.request
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

from ai_workflows import generate_web_project, run_group_task

try:
    from llama_cpp import Llama
except Exception:
    Llama = None

MODELS = [
    {
        "name": "Qwen 2.5 0.5B Instruct",
        "details": "Компактная модель · GGUF Q4_K_M · около 400 МБ",
        "filename": "qwen2.5-0.5b-instruct-q4_k_m.gguf",
        "url": "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf",
    },
    {
        "name": "SmolLM2 360M Instruct",
        "details": "Лёгкая модель · GGUF Q4_K_M · около 250 МБ",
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
APPS_DIR = Path.home() / "AI-STUDIO" / "apps"
GROUPS_FILE = Path.home() / "AI-STUDIO" / "groups.json"


class StudioApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("AI STUDIO")
        self.root.geometry("850x680")
        self.root.minsize(700, 560)
        self.root.configure(bg=BG)
        self.events: queue.Queue = queue.Queue()
        self.busy: set[str] = set()
        self.engine = None
        self.engine_path: Path | None = None
        self.history: list[dict[str, str]] = []
        self.status = tk.StringVar(value="Библиотека моделей готова")
        self.selected = tk.StringVar()
        self.groups = self._load_groups()
        self.active_group = tk.StringVar()
        self._build()
        self.refresh()
        self.root.after(100, self.process_events)

    def _build(self):
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=26, pady=(20, 8))
        tk.Label(header, text="AI STUDIO", bg=BG, fg=TEXT,
                 font=("Segoe UI", 25, "bold")).pack(anchor="w")
        tk.Label(header, text="Локальные модели · без облачного API",
                 bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w")

        tabs = tk.Frame(self.root, bg=BG)
        tabs.pack(fill="x", padx=26, pady=(10, 10))
        self.models_panel = tk.Frame(self.root, bg=BG)
        self.apps_panel = tk.Frame(self.root, bg=BG)
        self.chat_panel = tk.Frame(self.root, bg=BG)
        self.groups_panel = tk.Frame(self.root, bg=BG)
        tk.Button(tabs, text="Библиотека моделей", command=self.show_models,
                  bg="#343454", fg=TEXT, relief="flat", padx=14, pady=7).pack(side="left")
        tk.Button(tabs, text="Приложения", command=self.show_apps,
                  bg="#343454", fg=TEXT, relief="flat", padx=14, pady=7).pack(side="left", padx=8)
        tk.Button(tabs, text="Группы ИИ", command=self.show_groups,
                  bg="#343454", fg=TEXT, relief="flat", padx=14, pady=7).pack(side="left", padx=8)
        tk.Button(tabs, text="Чат", command=self.show_chat,
                  bg="#343454", fg=TEXT, relief="flat", padx=14, pady=7).pack(side="left", padx=8)

        self._build_models()
        self._build_apps()
        self._build_groups()
        self._build_chat()

        footer = tk.Frame(self.root, bg=PANEL, padx=14, pady=10)
        footer.pack(fill="x", side="bottom", padx=22, pady=16)
        tk.Label(footer, textvariable=self.status, bg=PANEL, fg=CYAN,
                 font=("Segoe UI", 9), wraplength=760, justify="left").pack(anchor="w")

        self.show_models()

    def _build_models(self):
        tk.Label(self.models_panel, text="Модели на устройстве",
                 bg=BG, fg=TEXT, font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(4, 10))
        self.cards = tk.Frame(self.models_panel, bg=BG)
        self.cards.pack(fill="both", expand=True)
        tk.Label(self.models_panel,
                 text="Для ответа без интернета скачай модель и нажми «Загрузить в память».",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9), wraplength=760).pack(anchor="w", pady=8)


    def _build_apps(self):
        tk.Label(self.apps_panel, text="Мои приложения", bg=BG, fg=TEXT,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(4, 6))
        tk.Label(self.apps_panel,
                 text="Здесь будут приложения, созданные ИИ и собранные в APK или EXE.",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9), wraplength=760).pack(anchor="w", pady=(0, 10))
        generator = tk.Frame(self.apps_panel, bg=PANEL, padx=12, pady=10)
        generator.pack(fill="x", pady=(0, 10))
        tk.Label(generator, text="Создать приложение по описанию", bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.project_prompt = tk.Entry(generator, bg="#292a48", fg=TEXT, insertbackground=TEXT,
                                       relief="flat", font=("Segoe UI", 10))
        self.project_prompt.pack(fill="x", pady=7, ipady=8)
        self.project_prompt.insert(0, "Создай приложение для заметок")
        tk.Button(generator, text="Сгенерировать проект", command=self.start_project_generation,
                  bg=ACCENT, fg="white", relief="flat", padx=12, pady=7).pack(anchor="e")
        self.apps_cards = tk.Frame(self.apps_panel, bg=BG)
        self.apps_cards.pack(fill="both", expand=True)
        tk.Button(self.apps_panel, text="Обновить список", command=self.refresh_apps,
                  bg="#343454", fg=TEXT, relief="flat", padx=12, pady=7).pack(anchor="w", pady=8)

    def start_project_generation(self):
        prompt = self.project_prompt.get().strip()
        if not prompt:
            return
        if self.engine is None:
            messagebox.showinfo("AI STUDIO", "Сначала скачай модель и загрузи её в память во вкладке «Чат».")
            return
        self.status.set("ИИ создаёт проект…")
        threading.Thread(target=self.project_worker, args=(prompt,), daemon=True).start()

    def project_worker(self, prompt):
        try:
            folder, metadata = generate_web_project(self.engine, prompt, APPS_DIR)
            self.events.put(("project_done", str(folder), metadata))
        except Exception as exc:
            self.events.put(("project_error", str(exc)))

    def refresh_apps(self):
        for child in self.apps_cards.winfo_children():
            child.destroy()
        APPS_DIR.mkdir(parents=True, exist_ok=True)
        entries = []
        for folder in sorted((p for p in APPS_DIR.iterdir() if p.is_dir()), key=lambda p: p.name.lower()):
            metadata = {}
            meta_file = folder / "app.json"
            try:
                metadata = json.loads(meta_file.read_text(encoding="utf-8")) if meta_file.is_file() else {}
            except (OSError, json.JSONDecodeError):
                metadata = {}
            binaries = list(folder.glob("*.exe")) + list(folder.glob("*.apk"))
            if metadata or binaries:
                entries.append((folder, metadata, binaries))
        if not entries:
            tk.Label(self.apps_cards,
                     text="Пока нет созданных приложений. После генерации и сборки они появятся здесь.",
                     bg=BG, fg=MUTED, font=("Segoe UI", 10), wraplength=720,
                     justify="left").pack(anchor="w", pady=14)
            return
        for folder, metadata, binaries in entries:
            card = tk.Frame(self.apps_cards, bg=PANEL, padx=14, pady=12)
            card.pack(fill="x", pady=6)
            name = str(metadata.get("name") or folder.name)
            description = str(metadata.get("description") or "Приложение, созданное в AI STUDIO")
            platform = str(metadata.get("platform") or "Платформа не указана")
            state = ("Готово · " + ", ".join(p.suffix[1:].upper() for p in binaries)
                     if binaries else str(metadata.get("status") or "Проект ещё не собран"))
            tk.Label(card, text=name, bg=PANEL, fg=TEXT,
                     font=("Segoe UI", 11, "bold")).pack(anchor="w")
            tk.Label(card, text=description, bg=PANEL, fg=MUTED,
                     wraplength=680, justify="left").pack(anchor="w", pady=(3, 0))
            tk.Label(card, text=f"{platform} · {state}", bg=PANEL, fg=CYAN,
                     font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(5, 0))
            actions = tk.Frame(card, bg=PANEL)
            actions.pack(anchor="e", pady=(5, 0))
            tk.Button(actions, text="Открыть папку", command=lambda p=folder: os.startfile(p),
                      bg=ACCENT, fg="white", relief="flat", padx=12, pady=6).pack(side="left", padx=4)
            archive = next(folder.glob("*.zip"), None)
            if archive:
                tk.Button(actions, text="Открыть ZIP", command=lambda p=archive: os.startfile(p),
                          bg="#343454", fg=TEXT, relief="flat", padx=12, pady=6).pack(side="left", padx=4)


    def _load_groups(self):
        try:
            data = json.loads(GROUPS_FILE.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (OSError, json.JSONDecodeError):
            return []

    def _save_groups(self):
        GROUPS_FILE.parent.mkdir(parents=True, exist_ok=True)
        GROUPS_FILE.write_text(json.dumps(self.groups, ensure_ascii=False, indent=2), encoding="utf-8")

    def _build_groups(self):
        tk.Label(self.groups_panel, text="Группы ИИ", bg=BG, fg=TEXT,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(4, 6))
        tk.Label(self.groups_panel,
                 text="Создавай рабочие группы, обсуждай проекты и распределяй задачи между участниками.",
                 bg=BG, fg=MUTED, wraplength=760).pack(anchor="w", pady=(0, 10))
        create = tk.Frame(self.groups_panel, bg=BG)
        create.pack(fill="x", pady=(0, 8))
        self.group_name = tk.Entry(create, bg="#292a48", fg=TEXT, insertbackground=TEXT,
                                   relief="flat", font=("Segoe UI", 10))
        self.group_name.pack(side="left", fill="x", expand=True, ipady=9, padx=(0, 8))
        self.group_name.insert(0, "Новая группа")
        tk.Button(create, text="Создать группу", command=self.create_group,
                  bg=ACCENT, fg="white", relief="flat", padx=12, pady=7).pack(side="right")
        self.group_list = tk.Listbox(self.groups_panel, bg=PANEL, fg=TEXT,
                                     selectbackground="#514b83", relief="flat", height=4)
        self.group_list.pack(fill="x", pady=(0, 8))
        self.group_list.bind("<<ListboxSelect>>", lambda _e: self.select_group())
        self.group_detail = tk.Frame(self.groups_panel, bg=BG)
        self.group_detail.pack(fill="both", expand=True)
        self.refresh_groups()

    def create_group(self):
        name = self.group_name.get().strip()
        if not name:
            messagebox.showinfo("Группы ИИ", "Введи название группы.")
            return
        self.groups.append({"name": name, "members": [], "tasks": [], "messages": []})
        self._save_groups()
        self.group_name.delete(0, "end")
        self.refresh_groups()
        self.group_list.selection_clear(0, "end")
        self.group_list.selection_set("end")
        self.select_group()

    def refresh_groups(self):
        if not hasattr(self, "group_list"):
            return
        self.group_list.delete(0, "end")
        for group in self.groups:
            self.group_list.insert("end", group.get("name", "Группа"))

    def select_group(self):
        selection = self.group_list.curselection()
        if not selection:
            return
        self.active_group.set(str(selection[0]))
        self.render_group()

    def render_group(self):
        for child in self.group_detail.winfo_children():
            child.destroy()
        try:
            group = self.groups[int(self.active_group.get())]
        except (ValueError, IndexError):
            tk.Label(self.group_detail, text="Создай группу, чтобы начать.", bg=BG, fg=MUTED).pack(anchor="w")
            return
        members = tk.Frame(self.group_detail, bg=BG)
        members.pack(fill="x", pady=(0, 8))
        tk.Label(members, text="Участники:", bg=BG, fg=TEXT).pack(side="left")
        member_var = tk.StringVar(value=group["members"][0] if group.get("members") else MODELS[0]["name"])
        member_box = ttk.Combobox(members, textvariable=member_var, state="readonly",
                                  values=[m["name"] for m in MODELS], width=28)
        member_box.pack(side="left", padx=8)
        def add_member():
            name = member_var.get()
            if name and name not in group["members"]:
                group["members"].append(name)
                self._save_groups()
                self.render_group()
        tk.Button(members, text="Добавить ИИ", command=add_member,
                  bg="#343454", fg=TEXT, relief="flat", padx=10, pady=5).pack(side="left")
        tk.Label(self.group_detail, text=", ".join(group.get("members", [])) or "Пока нет участников",
                 bg=BG, fg=MUTED, wraplength=700).pack(anchor="w", pady=(0, 8))
        tk.Label(self.group_detail, text="Задачи", bg=BG, fg=TEXT,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w")
        task_row = tk.Frame(self.group_detail, bg=BG)
        task_row.pack(fill="x", pady=5)
        task_entry = tk.Entry(task_row, bg="#292a48", fg=TEXT, insertbackground=TEXT, relief="flat")
        task_entry.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 8))
        assignee = tk.StringVar(value=group["members"][0] if group.get("members") else "Вся группа")
        options = ["Вся группа"] + group.get("members", [])
        ttk.Combobox(task_row, textvariable=assignee, state="readonly", values=options, width=22).pack(side="left", padx=(0, 8))
        def add_task():
            title = task_entry.get().strip()
            if not title:
                return
            group.setdefault("tasks", []).append({"title": title, "assignee": assignee.get(), "status": "Ожидает"})
            self._save_groups()
            self.render_group()
        tk.Button(task_row, text="Поставить", command=add_task,
                  bg=ACCENT, fg="white", relief="flat", padx=12, pady=6).pack(side="right")
        for task in group.get("tasks", []):
            tk.Label(self.group_detail,
                     text=f"• {task['title']}  —  {task['assignee']} · {task['status']}",
                     bg=BG, fg=MUTED, wraplength=720, justify="left").pack(anchor="w", pady=2)
        tk.Button(self.group_detail, text="Выполнить следующую задачу группой",
                  command=lambda idx=int(self.active_group.get()): self.run_next_group_task(idx),
                  bg=ACCENT, fg="white", relief="flat", padx=12, pady=7).pack(anchor="w", pady=(6, 2))
        tk.Label(self.group_detail, text="Общий чат группы", bg=BG, fg=TEXT,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(10, 4))
        chat = tk.Text(self.group_detail, bg=PANEL, fg=TEXT, relief="flat",
                       wrap="word", height=7, state="normal")
        chat.pack(fill="both", expand=True)
        for msg in group.get("messages", []):
            chat.insert("end", f"{msg['sender']}:\n{msg['text']}\n\n")
        chat.configure(state="disabled")
        message_row = tk.Frame(self.group_detail, bg=BG)
        message_row.pack(fill="x", pady=(6, 0))
        message_entry = tk.Entry(message_row, bg="#292a48", fg=TEXT, insertbackground=TEXT, relief="flat")
        message_entry.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 8))
        def send_group_message():
            value = message_entry.get().strip()
            if not value:
                return
            group.setdefault("messages", []).append({"sender": "Ты", "text": value})
            self._save_groups()
            self.render_group()
        tk.Button(message_row, text="Отправить", command=send_group_message,
                  bg=ACCENT, fg="white", relief="flat", padx=12, pady=6).pack(side="right")

    def run_next_group_task(self, group_index):
        if self.engine is None:
            messagebox.showinfo("Группы ИИ", "Сначала загрузи локальную модель во вкладке «Чат».")
            return
        group = self.groups[group_index]
        task = next((item for item in group.get("tasks", []) if item.get("status") == "Ожидает"), None)
        if task is None:
            messagebox.showinfo("Группы ИИ", "Нет ожидающих задач. Сначала добавь задачу.")
            return
        task["status"] = "Выполняется"
        self._save_groups()
        self.render_group()
        threading.Thread(target=self.group_worker, args=(group_index, task["title"], list(group.get("members", []))), daemon=True).start()
        self.status.set("Группа выполняет задачу…")

    def group_worker(self, group_index, task_title, members):
        try:
            def emit(sender, content):
                self.events.put(("group_message", group_index, sender, content))
            final = run_group_task(self.engine, task_title, members, emit)
            self.events.put(("group_done", group_index, task_title, final))
        except Exception as exc:
            self.events.put(("group_error", group_index, task_title, str(exc)))

    def show_groups(self):
        self.models_panel.pack_forget()
        self.apps_panel.pack_forget()
        self.chat_panel.pack_forget()
        self.groups_panel.pack(fill="both", expand=True, padx=26, pady=4)
        self.refresh_groups()

    def _build_chat(self):
        tk.Label(self.chat_panel, text="Локальный чат",
                 bg=BG, fg=TEXT, font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(4, 8))
        selector = tk.Frame(self.chat_panel, bg=BG)
        selector.pack(fill="x", pady=(0, 8))
        self.model_combo = ttk.Combobox(selector, textvariable=self.selected,
                                        state="readonly", width=48)
        self.model_combo.pack(side="left", padx=(0, 8))
        tk.Button(selector, text="Загрузить в память", command=self.load_selected,
                  bg=ACCENT, fg="white", relief="flat", padx=12, pady=7).pack(side="left")
        self.chat = tk.Text(self.chat_panel, bg=PANEL, fg=TEXT, insertbackground=TEXT,
                            relief="flat", wrap="word", font=("Segoe UI", 10),
                            padx=12, pady=12, state="disabled")
        self.chat.pack(fill="both", expand=True)
        composer = tk.Frame(self.chat_panel, bg=BG)
        composer.pack(fill="x", pady=(10, 0))
        self.prompt = tk.Entry(composer, bg="#292a48", fg=TEXT,
                               insertbackground=TEXT, relief="flat",
                               font=("Segoe UI", 10))
        self.prompt.pack(side="left", fill="x", expand=True, ipady=10, padx=(0, 8))
        self.prompt.bind("<Return>", lambda _event: self.send_message())
        tk.Button(composer, text="Отправить", command=self.send_message,
                  bg=ACCENT, fg="white", relief="flat", padx=16, pady=8).pack(side="right")

    def show_models(self):
        self.groups_panel.pack_forget()
        self.chat_panel.pack_forget()
        self.apps_panel.pack_forget()
        self.models_panel.pack(fill="both", expand=True, padx=26, pady=4)

    def show_apps(self):
        self.groups_panel.pack_forget()
        self.models_panel.pack_forget()
        self.chat_panel.pack_forget()
        self.apps_panel.pack(fill="both", expand=True, padx=26, pady=4)
        self.refresh_apps()

    def show_chat(self):
        self.groups_panel.pack_forget()
        self.apps_panel.pack_forget()
        self.models_panel.pack_forget()
        self.chat_panel.pack(fill="both", expand=True, padx=26, pady=4)
        self.refresh()

    def refresh(self):
        if hasattr(self, "cards"):
            for child in self.cards.winfo_children():
                child.destroy()
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        available = []
        for model in MODELS:
            path = MODEL_DIR / model["filename"]
            downloaded = path.is_file() and path.stat().st_size > 0
            if downloaded:
                available.append(model["name"])
            card = tk.Frame(self.cards, bg=PANEL, padx=16, pady=13)
            card.pack(fill="x", pady=6)
            left = tk.Frame(card, bg=PANEL)
            left.pack(side="left", fill="both", expand=True)
            tk.Label(left, text=model["name"], bg=PANEL, fg=TEXT,
                     font=("Segoe UI", 11, "bold")).pack(anchor="w")
            tk.Label(left, text=model["details"], bg=PANEL, fg=MUTED,
                     font=("Segoe UI", 9)).pack(anchor="w", pady=(3, 0))
            tk.Label(left, text="Скачана" if downloaded else "Не скачана",
                     bg=PANEL, fg=CYAN if downloaded else MUTED,
                     font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(5, 0))
            button = tk.Button(
                card, text="Скачано" if downloaded else "Скачать",
                state="disabled" if downloaded or model["filename"] in self.busy else "normal",
                command=lambda item=model: self.start_download(item),
                bg="#4a456d" if downloaded else ACCENT, fg="white",
                relief="flat", padx=15, pady=7
            )
            button.pack(side="right", padx=(10, 0))
        if hasattr(self, "model_combo"):
            self.model_combo["values"] = available
            if self.selected.get() not in available:
                self.selected.set(available[0] if available else "")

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
            request = urllib.request.Request(model["url"], headers={"User-Agent": "AI-STUDIO/0.1"})
            with urllib.request.urlopen(request, timeout=30) as response:
                total = int(response.headers.get("Content-Length") or 0)
                received = 0
                with temporary.open("wb") as output:
                    while True:
                        chunk = response.read(256 * 1024)
                        if not chunk:
                            break
                        output.write(chunk)
                        received += len(chunk)
                        self.events.put(("progress", model["name"], received, total))
            if not temporary.exists() or temporary.stat().st_size == 0:
                raise RuntimeError("Сервер вернул пустой файл")
            temporary.replace(target)
            self.events.put(("done", model["name"]))
        except Exception as exc:
            temporary.unlink(missing_ok=True)
            self.events.put(("error", model["name"], str(exc)))
        finally:
            self.events.put(("unlock", model["filename"]))

    def load_selected(self):
        name = self.selected.get()
        model = next((item for item in MODELS if item["name"] == name), None)
        if model is None:
            messagebox.showinfo("AI STUDIO", "Сначала скачай GGUF-модель.")
            return
        if Llama is None:
            messagebox.showerror(
                "Локальный движок не найден",
                "В этой сборке отсутствует llama-cpp-python. Переустанови приложение из сборки с движком."
            )
            return
        path = MODEL_DIR / model["filename"]
        if not path.is_file():
            messagebox.showerror("AI STUDIO", "Файл модели не найден.")
            return
        self.status.set("Загрузка модели в оперативную память…")
        threading.Thread(target=self.load_worker, args=(path,), daemon=True).start()

    def load_worker(self, path: Path):
        try:
            engine = Llama(model_path=str(path), n_ctx=2048, n_threads=max(1, (os.cpu_count() or 2) - 1), verbose=False)
            self.events.put(("loaded", path, engine))
        except Exception as exc:
            self.events.put(("load_error", str(exc)))

    def send_message(self):
        prompt = self.prompt.get().strip()
        if not prompt:
            return
        if self.engine is None:
            messagebox.showinfo("AI STUDIO", "Выбери скачанную модель и нажми «Загрузить в память».")
            return
        self.prompt.delete(0, "end")
        self.append_chat("Ты", prompt)
        self.history.append({"role": "user", "content": prompt})
        self.status.set("Модель генерирует ответ локально…")
        threading.Thread(target=self.generate_worker, daemon=True).start()

    def generate_worker(self):
        try:
            result = self.engine.create_chat_completion(
                messages=self.history[-12:],
                max_tokens=256,
                temperature=0.7,
            )
            answer = result["choices"][0]["message"]["content"] or "(пустой ответ)"
            self.events.put(("answer", answer))
        except Exception as exc:
            self.events.put(("generation_error", str(exc)))

    def append_chat(self, speaker, message):
        self.chat.configure(state="normal")
        self.chat.insert("end", f"{speaker}:\n{message}\n\n")
        self.chat.see("end")
        self.chat.configure(state="disabled")

    def process_events(self):
        try:
            while True:
                event = self.events.get_nowait()
                kind = event[0]
                if kind == "progress":
                    _, name, received, total = event
                    amount = received / 1024 / 1024
                    self.status.set(f"{name}: {received * 100 / total:.0f}% · {amount:.1f} МБ" if total else f"{name}: {amount:.1f} МБ")
                elif kind == "done":
                    self.status.set("Модель скачана: " + event[1])
                    self.refresh()
                elif kind == "error":
                    self.status.set("Ошибка загрузки: " + event[1])
                    messagebox.showerror("Ошибка загрузки", event[2])
                elif kind == "unlock":
                    self.busy.discard(event[1])
                    self.refresh()
                elif kind == "loaded":
                    _, path, engine = event
                    self.engine = engine
                    self.engine_path = path
                    self.history.clear()
                    self.status.set("Модель загружена в память. Чат работает офлайн.")
                    self.append_chat("AI STUDIO", "Модель готова. Можно общаться без интернета.")
                elif kind == "load_error":
                    self.status.set("Не удалось загрузить модель")
                    messagebox.showerror("Ошибка модели", event[1])
                elif kind == "project_done":
                    _, folder, metadata = event
                    self.status.set("Проект создан: " + metadata.get("name", "Приложение"))
                    self.refresh_apps()
                    messagebox.showinfo("AI STUDIO", "Проект создан. Исходники и ZIP находятся в:\n" + folder)
                elif kind == "project_error":
                    self.status.set("Не удалось создать проект")
                    messagebox.showerror("Генератор приложений", event[1])
                elif kind == "group_message":
                    _, group_index, sender, content = event
                    self.groups[group_index].setdefault("messages", []).append({"sender": sender, "text": content})
                    self._save_groups()
                    if self.active_group.get() == str(group_index):
                        self.render_group()
                elif kind == "group_done":
                    _, group_index, task_title, final = event
                    for task in self.groups[group_index].get("tasks", []):
                        if task.get("title") == task_title and task.get("status") == "Выполняется":
                            task["status"] = "Завершено"
                            task["result"] = final
                            break
                    self.groups[group_index].setdefault("messages", []).append({"sender": "Координатор · итог", "text": final})
                    self._save_groups()
                    if self.active_group.get() == str(group_index):
                        self.render_group()
                    self.status.set("Группа завершила задачу")
                elif kind == "group_error":
                    _, group_index, task_title, error = event
                    for task in self.groups[group_index].get("tasks", []):
                        if task.get("title") == task_title and task.get("status") == "Выполняется":
                            task["status"] = "Ошибка"
                            task["result"] = error
                    self._save_groups()
                    if self.active_group.get() == str(group_index):
                        self.render_group()
                    self.status.set("Ошибка выполнения задачи группой: " + error)
                elif kind == "answer":
                    self.history.append({"role": "assistant", "content": event[1]})
                    self.append_chat("ИИ", event[1])
                    self.status.set("Готово · ответ создан локально")
                elif kind == "generation_error":
                    self.status.set("Ошибка генерации")
                    messagebox.showerror("Ошибка генерации", event[1])
        except queue.Empty:
            pass
        self.root.after(100, self.process_events)

    def open_folder(self):
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(MODEL_DIR)
        except OSError as exc:
            messagebox.showerror("AI STUDIO", str(exc))


if __name__ == "__main__":
    app_root = tk.Tk()
    StudioApp(app_root)
    app_root.mainloop()
