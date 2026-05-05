import tkinter as tk
from tkinter import ttk, messagebox
import json
from pathlib import Path
from datetime import datetime

TRAININGS_FILE = Path("trainings.json")

TRAINING_TYPES = [
    "бег",
    "плавание",
    "силовая",
    "йога",
    "велосипед",
    "растяжка",
    "кроссфит",
    "другое"
]


class TrainingPlanner:
    def __init__(self, root):
        self.root = root
        self.root.title("Training Planner")
        self.root.geometry("900x600")
        self.root.resizable(True, True)

        self.trainings = self.load_trainings()
        self.filtered_trainings = self.trainings.copy()

        self._create_widgets()
        self._refresh_table()

    def _create_widgets(self):
        # Форма добавления
        form_frame = ttk.LabelFrame(self.root, text="Добавить тренировку", padding="10")
        form_frame.pack(fill=tk.X, padx=5, pady=5)

        # Дата
        ttk.Label(form_frame, text="Дата (ДД.ММ.ГГГГ):").grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        self.date_var = tk.StringVar(value=datetime.now().strftime("%d.%m.%Y"))
        self.date_entry = ttk.Entry(form_frame, textvariable=self.date_var, width=15)
        self.date_entry.grid(row=0, column=1, padx=5, pady=2)

        # Тип тренировки
        ttk.Label(form_frame, text="Тип тренировки:").grid(row=0, column=2, sticky=tk.W, padx=5, pady=2)
        self.type_var = tk.StringVar(value=TRAINING_TYPES[0])
        self.type_combo = ttk.Combobox(
            form_frame, textvariable=self.type_var,
            values=TRAINING_TYPES, state="readonly", width=15
        )
        self.type_combo.grid(row=0, column=3, padx=5, pady=2)

        # Длительность
        ttk.Label(form_frame, text="Длительность (мин):").grid(row=0, column=4, sticky=tk.W, padx=5, pady=2)
        self.duration_var = tk.StringVar()
        self.duration_entry = ttk.Entry(form_frame, textvariable=self.duration_var, width=10)
        self.duration_entry.grid(row=0, column=5, padx=5, pady=2)

        # Кнопка добавления
        add_btn = ttk.Button(form_frame, text="➕ Добавить тренировку", command=self.add_training)
        add_btn.grid(row=0, column=6, padx=10, pady=2)

        # Панель фильтрации
        filter_frame = ttk.LabelFrame(self.root, text="Фильтры", padding="10")
        filter_frame.pack(fill=tk.X, padx=5, pady=5)

        # Фильтр по типу
        ttk.Label(filter_frame, text="Тип:").grid(row=0, column=0, sticky=tk.W, padx=5)
        self.filter_type_var = tk.StringVar(value="все")
        filter_type_combo = ttk.Combobox(
            filter_frame, textvariable=self.filter_type_var,
            values=["все"] + TRAINING_TYPES, state="readonly", width=15
        )
        filter_type_combo.grid(row=0, column=1, padx=5)
        filter_type_combo.bind("<<ComboboxSelected>>", lambda e: self._apply_filters())

        # Фильтр по дате "с"
        ttk.Label(filter_frame, text="Дата с:").grid(row=0, column=2, sticky=tk.W, padx=5)
        self.filter_date_from_var = tk.StringVar()
        self.filter_date_from = ttk.Entry(filter_frame, textvariable=self.filter_date_from_var, width=12)
        self.filter_date_from.grid(row=0, column=3, padx=5)

        # Фильтр по дате "по"
        ttk.Label(filter_frame, text="Дата по:").grid(row=0, column=4, sticky=tk.W, padx=5)
        self.filter_date_to_var = tk.StringVar()
        self.filter_date_to = ttk.Entry(filter_frame, textvariable=self.filter_date_to_var, width=12)
        self.filter_date_to.grid(row=0, column=5, padx=5)

        # Кнопки фильтрации
        apply_btn = ttk.Button(filter_frame, text="🔍 Применить", command=self._apply_filters)
        apply_btn.grid(row=0, column=6, padx=5)

        clear_btn = ttk.Button(filter_frame, text="✖ Сбросить", command=self._clear_filters)
        clear_btn.grid(row=0, column=7, padx=5)

        # Таблица тренировок
        table_frame = ttk.LabelFrame(self.root, text="Тренировки", padding="5")
        table_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        columns = ("date", "type", "duration")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=12)

        self.tree.heading("date", text="Дата")
        self.tree.heading("type", text="Тип тренировки")
        self.tree.heading("duration", text="Длительность (мин)")

        self.tree.column("date", width=150, anchor=tk.CENTER)
        self.tree.column("type", width=200, anchor=tk.CENTER)
        self.tree.column("duration", width=150, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Кнопка удаления
        btn_frame = ttk.Frame(table_frame)
        btn_frame.pack(fill=tk.X, pady=5)
        delete_btn = ttk.Button(btn_frame, text="🗑 Удалить выбранное", command=self.delete_training)
        delete_btn.pack(side=tk.RIGHT, padx=5)

        # Панель итогов
        summary_frame = ttk.LabelFrame(self.root, text="Статистика", padding="10")
        summary_frame.pack(fill=tk.X, padx=5, pady=5)

        self.summary_var = tk.StringVar(value="Всего тренировок: 0 | Общая длительность: 0 мин")
        ttk.Label(summary_frame, textvariable=self.summary_var, font=("Arial", 11, "bold")).pack()

        # Статус-бар
        self.status_var = tk.StringVar(value="Готов к работе")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

    def load_trainings(self):
        try:
            if TRAININGS_FILE.exists():
                with open(TRAININGS_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
        except (json.JSONDecodeError, IOError):
            messagebox.showwarning("Ошибка", "Не удалось загрузить данные. Создан новый файл.")
        return []

    def save_trainings(self):
        with open(TRAININGS_FILE, "w", encoding="utf-8") as f:
            json.dump(self.trainings, f, indent=2, ensure_ascii=False)

    def _validate_date(self, date_str):
        try:
            datetime.strptime(date_str, "%d.%m.%Y")
            return True, date_str
        except ValueError:
            return False, "Дата должна быть в формате ДД.ММ.ГГГГ."

    def _validate_duration(self, duration_str):
        try:
            duration = int(duration_str)
            if duration <= 0:
                return False, "Длительность должна быть положительным числом."
            if duration > 1440:
                return False, "Длительность не может превышать 1440 минут (24 часа)."
            return True, duration
        except ValueError:
            return False, "Длительность должна быть целым числом."

    def add_training(self):
        date_str = self.date_var.get().strip()
        training_type = self.type_var.get()
        duration_str = self.duration_var.get().strip()

        # Валидация даты
        valid, result = self._validate_date(date_str)
        if not valid:
            messagebox.showwarning("Валидация", result)
            return

        # Валидация длительности
        valid, result = self._validate_duration(duration_str)
        if not valid:
            messagebox.showwarning("Валидация", result)
            return

        training = {
            "date": date_str,
            "type": training_type,
            "duration": result
        }

        self.trainings.append(training)
        self.save_trainings()
        self._apply_filters()

        self.duration_var.set("")
        self.status_var.set(f"Добавлена тренировка: {training_type}, {result} мин")

    def _apply_filters(self):
        type_filter = self.filter_type_var.get()
        date_from = self.filter_date_from_var.get().strip()
        date_to = self.filter_date_to_var.get().strip()

        self.filtered_trainings = self.trainings.copy()

        # Фильтр по типу
        if type_filter != "все":
            self.filtered_trainings = [
                t for t in self.filtered_trainings
                if t["type"] == type_filter
            ]

        # Фильтр по дате "с"
        if date_from:
            try:
                from_date = datetime.strptime(date_from, "%d.%m.%Y")
                self.filtered_trainings = [
                    t for t in self.filtered_trainings
                    if datetime.strptime(t["date"], "%d.%m.%Y") >= from_date
                ]
            except ValueError:
                messagebox.showwarning("Ошибка", "Неверный формат даты «с».")
                return

        # Фильтр по дате "по"
        if date_to:
            try:
                to_date = datetime.strptime(date_to, "%d.%m.%Y")
                self.filtered_trainings = [
                    t for t in self.filtered_trainings
                    if datetime.strptime(t["date"], "%d.%m.%Y") <= to_date
                ]
            except ValueError:
                messagebox.showwarning("Ошибка", "Неверный формат даты «по».")
                return

        self._refresh_table()
        self._update_summary()

    def _clear_filters(self):
        self.filter_type_var.set("все")
        self.filter_date_from_var.set("")
        self.filter_date_to_var.set("")
        self.filtered_trainings = self.trainings.copy()
        self._refresh_table()
        self._update_summary()
        self.status_var.set("Фильтры сброшены")

    def _refresh_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        for training in self.filtered_trainings:
            self.tree.insert("", tk.END, values=(
                training["date"],
                training["type"],
                f"{training['duration']} мин"
            ))

    def _update_summary(self):
        total_count = len(self.filtered_trainings)
        total_duration = sum(t["duration"] for t in self.filtered_trainings)
        self.summary_var.set(
            f"Всего тренировок: {total_count} | Общая длительность: {total_duration} мин"
        )

    def delete_training(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Выбор", "Выберите тренировку для удаления.")
            return

        if messagebox.askyesno("Удаление", "Удалить выбранную тренировку?"):
            item = self.tree.item(selected[0])
            values = item["values"]
            date, training_type, duration_str = values[0], values[1], values[2]
            duration = int(duration_str.replace(" мин", ""))

            for training in self.trainings:
                if (training["date"] == date and
                    training["type"] == training_type and
                    training["duration"] == duration):
                    self.trainings.remove(training)
                    self.save_trainings()
                    self._apply_filters()
                    self.status_var.set(f"Удалена тренировка: {training_type}, {duration} мин")
                    return

if __name__ == "__main__":
    root = tk.Tk()
    app = TrainingPlanner(root)
    root.mainloop()