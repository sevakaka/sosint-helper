"""Kivy interface for Sosint Helper Mobile."""
from __future__ import annotations

import threading
from pathlib import Path

from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView

from .search import search_public_web


class SosintHelperApp(App):
    title = "Sosint Helper"

    def build(self):
        root = BoxLayout(orientation="vertical", padding=14, spacing=10)
        root.add_widget(Label(
            text="[b]SOSINT HELPER[/b]\n[ size=13 ]Поиск по открытым источникам[/size]",
            markup=True, size_hint_y=None, height=62
        ))
        self.query = TextInput(
            hint_text="Поисковый запрос или публичный username",
            multiline=False, size_hint_y=None, height=48
        )
        root.add_widget(self.query)

        actions = BoxLayout(size_hint_y=None, height=46, spacing=8)
        self.search_button = Button(text="Искать")
        self.search_button.bind(on_press=self.start_search)
        actions.add_widget(self.search_button)
        clear_button = Button(text="Очистить")
        clear_button.bind(on_press=self.clear_results)
        actions.add_widget(clear_button)
        root.add_widget(actions)

        self.status = Label(text="Готово. Введите запрос.", size_hint_y=None, height=34)
        root.add_widget(self.status)

        scroll = ScrollView()
        self.results = Label(
            text="Результаты появятся здесь.",
            size_hint_y=None, halign="left", valign="top",
            text_size=(None, None), markup=False
        )
        self.results.bind(texture_size=self._resize_results)
        scroll.add_widget(self.results)
        root.add_widget(scroll)

        root.add_widget(Label(
            text="Только публичные источники. Проверяйте результаты вручную.",
            size_hint_y=None, height=28, font_size="11sp"
        ))
        return root

    def _resize_results(self, instance, size):
        instance.height = size[1] + 20
        instance.text_size = (instance.width, None)

    def clear_results(self, *_):
        self.query.text = ""
        self.results.text = "Результаты появятся здесь."
        self.status.text = "Очищено."

    def start_search(self, *_):
        query = self.query.text.strip()
        if not query:
            self.status.text = "Сначала введите запрос."
            return
        self.search_button.disabled = True
        self.status.text = "Выполняю поиск…"
        threading.Thread(target=self._search_worker, args=(query,), daemon=True).start()

    def _search_worker(self, query):
        try:
            data = search_public_web(query)
            Clock.schedule_once(lambda dt: self._show_results(data), 0)
        except Exception as exc:
            Clock.schedule_once(lambda dt, error=str(exc): self._show_error(error), 0)

    def _show_error(self, error):
        self.search_button.disabled = False
        self.status.text = "Поиск не выполнен."
        self.results.text = f"Ошибка: {error}\nПроверьте подключение и попробуйте позже."

    def _show_results(self, data):
        self.search_button.disabled = False
        self.status.text = f"Найдено результатов: {len(data)}"
        if not data:
            self.results.text = "Ничего не найдено. Поисковый сервис мог ограничить запрос."
            return
        blocks = []
        for number, item in enumerate(data, 1):
            blocks.append(f"{number}. {item['title']}\n{item['url']}\n{item['snippet']}")
        self.results.text = "\n\n".join(blocks)


if __name__ == "__main__":
    SosintHelperApp().run()
