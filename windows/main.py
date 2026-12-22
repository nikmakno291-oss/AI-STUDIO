import tkinter as tk
import urllib.request
from pathlib import Path
import threading

MODELS = [
    ("Qwen 2.5 0.5B (GGUF Q4_K_M)", "qwen2.5-0.5b-instruct-q4_k_m.gguf",
     "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf"),
    ("SmolLM2 360M (GGUF Q4_K_M)", "smollm2-360m-instruct-q4_k_m.gguf",
     "https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct-GGUF/resolve/main/smollm2-360m-instruct-q4_k_m.gguf"),
]

root = tk.Tk()
root.title("AI STUDIO")
root.geometry("620x440")
root.configure(bg="#111326")
tk.Label(root, text="AI STUDIO", fg="white", bg="#111326", font=("Segoe UI", 24, "bold")).pack(pady=(22, 2))
tk.Label(root, text="Локальная библиотека моделей", fg="#b9b8d5", bg="#111326").pack()
status = tk.StringVar(value="Выбери модель для загрузки.")
tk.Label(root, textvariable=status, fg="#73dceb", bg="#111326", wraplength=560).pack(pady=16)

def download(model):
    name, filename, url = model
    folder = Path.home() / "AI-STUDIO" / "models"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / filename
    def worker():
        try:
            status.set("Загрузка: " + name)
            urllib.request.urlretrieve(url, target)
            status.set("Готово: " + str(target))
        except Exception as exc:
            status.set("Ошибка загрузки: " + str(exc))
    threading.Thread(target=worker, daemon=True).start()

for model in MODELS:
    frame = tk.Frame(root, bg="#242541", padx=16, pady=14)
    frame.pack(fill="x", padx=24, pady=8)
    tk.Label(frame, text=model[0], fg="white", bg="#242541", font=("Segoe UI", 12, "bold")).pack(side="left")
    tk.Button(frame, text="Скачать", command=lambda m=model: download(m), bg="#8d7cff", fg="white", relief="flat").pack(side="right")
tk.Label(root, text="Скачивание моделей работает. Запуск ИИ будет добавлен после интеграции llama.cpp.", fg="#aaa9c1", bg="#111326", wraplength=560).pack(pady=16)
root.mainloop()
