"""Small Tkinter installer/launcher for EndeavourOS and other Linux desktops."""
from __future__ import annotations

import os
import subprocess
import sys
import venv
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox

PROJECT = Path(__file__).resolve().parent


class Installer(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Sosint Helper — установка")
        self.geometry("520x300")
        self.resizable(False, False)
        tk.Label(self, text="Sosint Helper", font=("Sans", 18, "bold")).pack(pady=(18, 4))
        tk.Label(self, text="Установка зависимостей и запуск Telegram-бота").pack()
        self.target = tk.StringVar(value=str(PROJECT))
        tk.Label(self, text="Каталог проекта:").pack(anchor="w", padx=24, pady=(18, 2))
        row = tk.Frame(self)
        row.pack(fill="x", padx=24)
        tk.Entry(row, textvariable=self.target).pack(side="left", fill="x", expand=True)
        tk.Button(row, text="Выбрать", command=self.choose).pack(side="left", padx=(6, 0))
        tk.Button(self, text="Установить зависимости", command=self.install).pack(pady=16)
        tk.Button(self, text="Открыть .env для настройки", command=self.open_env).pack()
        tk.Button(self, text="Запустить бота", command=self.launch).pack(pady=8)
        tk.Label(self, text="Нужен Python 3.10+ и токен Telegram-бота.", fg="gray").pack(pady=8)

    def choose(self) -> None:
        path = filedialog.askdirectory()
        if path:
            self.target.set(path)

    def project(self) -> Path:
        return Path(self.target.get()).expanduser().resolve()

    def install(self) -> None:
        project = self.project()
        try:
            env = project / ".venv"
            if not env.exists():
                venv.EnvBuilder(with_pip=True).create(env)
            python = env / "bin" / "python"
            subprocess.run([str(python), "-m", "pip", "install", "-r",
                            str(project / "requirements.txt")], check=True)
            example, config = project / ".env.example", project / ".env"
            if example.exists() and not config.exists():
                config.write_text(example.read_text(encoding="utf-8"), encoding="utf-8")
            messagebox.showinfo("Готово", "Зависимости установлены. Заполните BOT_TOKEN в .env.")
        except Exception as exc:
            messagebox.showerror("Ошибка установки", str(exc))

    def open_env(self) -> None:
        path = self.project() / ".env"
        if not path.exists():
            messagebox.showerror("Нет .env", "Сначала нажмите «Установить зависимости».")
            return
        subprocess.Popen(["xdg-open", str(path)])

    def launch(self) -> None:
        python = self.project() / ".venv" / "bin" / "python"
        if not python.exists():
            messagebox.showerror("Не установлено", "Сначала установите зависимости.")
            return
        subprocess.Popen([str(python), str(self.project() / "bot.py")],
                         cwd=str(self.project()), start_new_session=True)
        messagebox.showinfo("Запуск", "Бот запущен в отдельном процессе.")


if __name__ == "__main__":
    Installer().mainloop()
