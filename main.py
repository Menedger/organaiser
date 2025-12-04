import json
import datetime
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from tkinter.scrolledtext import ScrolledText
import os
from tkinter import colorchooser


class Task:
    def __init__(self, id, title, description, deadline, priority, category, completed=False, created_at=None):
        self.id = id
        self.title = title
        self.description = description
        self.deadline = deadline  # datetime.date
        self.priority = priority  # 'low', 'medium', 'high'
        self.category = category
        self.completed = completed
        self.created_at = created_at or datetime.datetime.now()

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'dead2line': self.deadline.isoformat(),
            'priority': self.priority,
            'category': self.category,
            'completed': self.completed,
            'created_at': self.created_at.isoformat()
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            id=data['id'],
            title=data['title'],
            description=data['description'],
            deadline=datetime.datetime.fromisoformat(data['deadline']).date(),
            priority=data['priority'],
            category=data['category'],
            completed=data['completed'],
            created_at=datetime.datetime.fromisoformat(data['created_at'])
        )


class Settings:
    def __init__(self, view_mode='list', sort_by='deadline', theme='default', show_completed=True):
        self.view_mode = view_mode
        self.sort_by = sort_by
        self.theme = theme
        self.show_completed = show_completed

    def to_dict(self):
        return {
            'view_mode': self.view_mode,
            'sort_by': self.sort_by,
            'theme': self.theme,
            'show_completed': self.show_completed
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            view_mode=data.get('view_mode', 'list'),
            sort_by=data.get('sort_by', 'deadline'),
            theme=data.get('theme', 'default'),
            show_completed=data.get('show_completed', True)
        )


class TaskPlannerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Планировщик задач")
        self.geometry("1000x700")
        self.tasks = []
        self.next_id = 1
        self.settings = Settings()
        self.filtered_tasks = []
        self.current_filter = "all"

        # Создание папки для данных, если её нет
        if not os.path.exists('data'):
            os.makedirs('data')

        self.load_data()
        self.apply_theme()

        # Создание виджетов
        self.create_widgets()
        self.update_task_list()

    def apply_theme(self):
        if self.settings.theme == 'dark':
            self.configure(bg='#2E2E2E')
            style = ttk.Style()
            style.theme_use('clam')
            style.configure("Treeview",
                            background="#3C3F41",
                            foreground="white",
                            fieldbackground="#3C3F41")
            style.configure('Treeview.Heading',
                            background='#2B2B2B',
                            foreground='white')
            style.map('Treeview',
                      background=[('selected', '#4A4A4A')])
        else:
            self.configure(bg='SystemButtonFace')
            style = ttk.Style()
            style.theme_use('clam')

    def load_data(self):
        try:
            with open('data/tasks.json', 'r', encoding='utf-8') as f:
                tasks_data = json.load(f)
                self.tasks = [Task.from_dict(task) for task in tasks_data]
                if self.tasks:
                    self.next_id = max(task.id for task in self.tasks) + 1
        except (FileNotFoundError, json.JSONDecodeError):
            self.tasks = []

        try:
            with open('data/settings.json', 'r', encoding='utf-8') as f:
                settings_data = json.load(f)
                self.settings = Settings.from_dict(settings_data)
        except (FileNotFoundError, json.JSONDecodeError):
            pass

    def save_data(self):
        try:
            with open('data/tasks.json', 'w', encoding='utf-8') as f:
                json.dump([task.to_dict() for task in self.tasks], f, indent=2, ensure_ascii=False)
            with open('data/settings.json', 'w', encoding='utf-8') as f:
                json.dump(self.settings.to_dict(), f, indent=2, ensure_ascii=False)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка сохранения: {e}")

    def create_widgets(self):
        # Главный фрейм
        main_frame = tk.Frame(self)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Панель управления
        control_frame = tk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=5)

        # Кнопки управления
        buttons = [
            ("Добавить задачу", self.add_task),
            ("Редактировать", self.edit_task),
            ("Удалить", self.delete_task),
            ("Отметить выполненной", self.toggle_task),
            ("Поиск", self.search_tasks),
            ("Настройки", self.customize_interface),
            ("Проверить сроки", self.check_deadlines),
            ("Экспорт", self.export_tasks),
            ("Статистика", self.show_statistics)
        ]

        for i, (text, command) in enumerate(buttons):
            btn = tk.Button(control_frame, text=text, command=command, width=15)
            btn.grid(row=0, column=i, padx=2)

        # Панель фильтров
        filter_frame = tk.Frame(main_frame)
        filter_frame.pack(fill=tk.X, pady=5)

        tk.Label(filter_frame, text="Фильтры:").grid(row=0, column=0, padx=5)

        filter_options = [
            ("Все задачи", "all"),
            ("Активные", "active"),
            ("Завершенные", "completed"),
            ("Высокий приоритет", "high_priority"),
            ("Срочные (3 дня)", "urgent")
        ]

        for i, (text, value) in enumerate(filter_options, 1):
            btn = tk.Button(filter_frame, text=text, command=lambda v=value: self.apply_filter(v))
            btn.grid(row=0, column=i, padx=2)

        # Поле поиска
        search_frame = tk.Frame(main_frame)
        search_frame.pack(fill=tk.X, pady=5)

        tk.Label(search_frame, text="Поиск:").grid(row=0, column=0, padx=5)
        self.search_entry = tk.Entry(search_frame, width=30)
        self.search_entry.grid(row=0, column=1, padx=5)
        self.search_entry.bind('<KeyRelease>', self.search_tasks_real_time)

        # Список задач
        list_frame = tk.Frame(main_frame)
        list_frame.pack(fill=tk.BOTH, expand=True)

        # Treeview с прокруткой
        tree_scroll = tk.Scrollbar(list_frame)
        tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree = ttk.Treeview(list_frame,
                                 columns=("ID", "Название", "Категория", "Срок", "Приоритет", "Статус"),
                                 show="headings",
                                 yscrollcommand=tree_scroll.set,
                                 height=20)

        tree_scroll.config(command=self.tree.yview)

        # Настройка колонок
        columns = [
            ("ID", 50),
            ("Название", 200),
            ("Категория", 100),
            ("Срок", 100),
            ("Приоритет", 100),
            ("Статус", 100)
        ]

        for col, width in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=width)

        self.tree.pack(fill=tk.BOTH, expand=True)
        self.tree.bind('<Double-1>', self.on_task_double_click)

    def apply_filter(self, filter_type):
        self.current_filter = filter_type
        self.update_task_list()

    def search_tasks_real_time(self, event=None):
        query = self.search_entry.get().lower()
        if not query:
            self.update_task_list()
            return

        filtered = []
        for task in self.tasks:
            if (query in task.title.lower() or
                    query in task.description.lower() or
                    query in task.category.lower()):
                filtered.append(task)

        self.filtered_tasks = filtered
        self.update_task_list()

    def update_task_list(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        # Применяем фильтры
        tasks_to_show = self.tasks

        if self.search_entry.get():
            tasks_to_show = self.filtered_tasks
        else:
            if self.current_filter == "active":
                tasks_to_show = [t for t in self.tasks if not t.completed]
            elif self.current_filter == "completed":
                tasks_to_show = [t for t in self.tasks if t.completed]
            elif self.current_filter == "high_priority":
                tasks_to_show = [t for t in self.tasks if t.priority == "high" and not t.completed]
            elif self.current_filter == "urgent":
                today = datetime.date.today()
                tasks_to_show = [t for t in self.tasks if not t.completed and (t.deadline - today).days <= 3]

        # Сортировка
        if self.settings.sort_by == 'deadline':
            sorted_tasks = sorted(tasks_to_show, key=lambda t: t.deadline)
        elif self.settings.sort_by == 'priority':
            priority_order = {'high': 3, 'medium': 2, 'low': 1}
            sorted_tasks = sorted(tasks_to_show, key=lambda t: priority_order[t.priority], reverse=True)
        else:  # created_at
            sorted_tasks = sorted(tasks_to_show, key=lambda t: t.created_at)

        # Добавляем задачи в список
        for task in sorted_tasks:
            status = "Выполнена" if task.completed else "Активна"
            days_left = (task.deadline - datetime.date.today()).days

            # Цветовое кодирование
            tags = ()
            if task.completed:
                tags = ('completed',)
            elif days_left < 0:
                tags = ('overdue',)
            elif days_left <= 3:
                tags = ('urgent',)
            elif task.priority == 'high':
                tags = ('high',)

            self.tree.insert("", tk.END,
                             values=(task.id, task.title, task.category,
                                     task.deadline.strftime('%d.%m.%Y'),
                                     task.priority, status),
                             tags=tags)

        # Настройка цветов
        self.tree.tag_configure('completed', background='#DFF0D8')
        self.tree.tag_configure('overdue', background='#F2DEDE')
        self.tree.tag_configure('urgent', background='#FCF8E3')
        self.tree.tag_configure('high', background='#FCEFEF')

    def on_task_double_click(self, event):
        self.show_task_details()

    def show_task_details(self):
        selected = self.tree.selection()
        if not selected:
            return

        item = self.tree.item(selected[0])
        task_id = int(item['values'][0])
        task = next((t for t in self.tasks if t.id == task_id), None)

        if not task:
            return

        detail_window = tk.Toplevel(self)
        detail_window.title(f"Детали задачи: {task.title}")
        detail_window.geometry("500x400")

        frame = tk.Frame(detail_window, padx=10, pady=10)
        frame.pack(fill=tk.BOTH, expand=True)

        details = [
            ("ID:", task.id),
            ("Название:", task.title),
            ("Описание:", task.description),
            ("Категория:", task.category),
            ("Срок:", task.deadline.strftime('%d.%m.%Y')),
            ("Приоритет:", task.priority),
            ("Статус:", "Выполнена" if task.completed else "Активна"),
            ("Создана:", task.created_at.strftime('%d.%m.%Y %H:%M'))
        ]

        for i, (label, value) in enumerate(details):
            tk.Label(frame, text=label, font=('Arial', 10, 'bold')).grid(row=i, column=0, sticky='w', pady=2)
            tk.Label(frame, text=value).grid(row=i, column=1, sticky='w', pady=2)

        # Кнопки управления
        btn_frame = tk.Frame(frame)
        btn_frame.grid(row=len(details), column=0, columnspan=2, pady=10)

        tk.Button(btn_frame, text="Редактировать",
                  command=lambda: [self.edit_task(), detail_window.destroy()]).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Отметить выполненной",
                  command=lambda: [self.toggle_task(), detail_window.destroy()]).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Закрыть",
                  command=detail_window.destroy).pack(side=tk.LEFT, padx=5)

    def add_task(self):
        add_window = tk.Toplevel(self)
        add_window.title("Добавить задачу")
        add_window.geometry("500x500")

        frame = tk.Frame(add_window, padx=10, pady=10)
        frame.pack(fill=tk.BOTH, expand=True)

        # Поля формы
        fields = [
            ("Название*", "title", ""),
            ("Описание", "description", ""),
            ("Категория", "category", ""),
            ("Срок (ДД.ММ.ГГГГ)*", "deadline", datetime.date.today().strftime('%d.%m.%Y')),
            ("Приоритет", "priority", "medium")
        ]

        entries = {}
        for i, (label, key, default) in enumerate(fields):
            tk.Label(frame, text=label).grid(row=i, column=0, sticky='w', pady=5)

            if key == 'priority':
                var = tk.StringVar(value=default)
                entry = ttk.Combobox(frame, textvariable=var, values=["low", "medium", "high"])
                entry.grid(row=i, column=1, sticky='ew', pady=5, padx=5)
                entries[key] = var
            else:
                entry = tk.Entry(frame)
                entry.insert(0, default)
                entry.grid(row=i, column=1, sticky='ew', pady=5, padx=5)
                entries[key] = entry

        # Разделение колонок
        frame.columnconfigure(1, weight=1)

        def save_task():
            # Валидация
            title = entries['title'].get().strip()
            if not title:
                messagebox.showerror("Ошибка", "Название не может быть пустым!")
                return

            deadline_str = entries['deadline'].get().strip()
            try:
                deadline = datetime.datetime.strptime(deadline_str, "%d.%m.%Y").date()
            except ValueError:
                messagebox.showerror("Ошибка", "Неверный формат даты! Используйте ДД.ММ.ГГГГ")
                return

            # Создание задачи
            task = Task(
                self.next_id,
                title,
                entries['description'].get().strip(),
                deadline,
                entries['priority'].get(),
                entries['category'].get().strip()
            )

            self.tasks.append(task)
            self.next_id += 1
            self.save_data()
            self.update_task_list()
            add_window.destroy()
            messagebox.showinfo("Успех", "Задача добавлена!")

        # Кнопки
        btn_frame = tk.Frame(frame)
        btn_frame.grid(row=len(fields) + 1, column=0, columnspan=2, pady=10)

        tk.Button(btn_frame, text="Сохранить", command=save_task).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Отмена", command=add_window.destroy).pack(side=tk.LEFT, padx=5)

    def edit_task(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Ошибка", "Выберите задачу!")
            return

        item = self.tree.item(selected[0])
        task_id = int(item['values'][0])
        task = next((t for t in self.tasks if t.id == task_id), None)

        if not task:
            messagebox.showerror("Ошибка", "Задача не найдена!")
            return

        edit_window = tk.Toplevel(self)
        edit_window.title("Редактировать задачу")
        edit_window.geometry("500x500")

        frame = tk.Frame(edit_window, padx=10, pady=10)
        frame.pack(fill=tk.BOTH, expand=True)

        # Поля формы
        fields = [
            ("Название*", "title", task.title),
            ("Описание", "description", task.description),
            ("Категория", "category", task.category),
            ("Срок (ДД.ММ.ГГГГ)*", "deadline", task.deadline.strftime('%d.%m.%Y')),
            ("Приоритет", "priority", task.priority)
        ]

        entries = {}
        for i, (label, key, default) in enumerate(fields):
            tk.Label(frame, text=label).grid(row=i, column=0, sticky='w', pady=5)

            if key == 'priority':
                var = tk.StringVar(value=default)
                entry = ttk.Combobox(frame, textvariable=var, values=["low", "medium", "high"])
                entry.grid(row=i, column=1, sticky='ew', pady=5, padx=5)
                entries[key] = var
            else:
                entry = tk.Entry(frame)
                entry.insert(0, default)
                entry.grid(row=i, column=1, sticky='ew', pady=5, padx=5)
                entries[key] = entry

        # Статус выполнения
        tk.Label(frame, text="Статус").grid(row=len(fields), column=0, sticky='w', pady=5)
        completed_var = tk.BooleanVar(value=task.completed)
        tk.Checkbutton(frame, text="Выполнена", variable=completed_var).grid(row=len(fields), column=1, sticky='w',
                                                                             pady=5)

        # Разделение колонок
        frame.columnconfigure(1, weight=1)

        def save_edit():
            # Валидация
            title = entries['title'].get().strip()
            if not title:
                messagebox.showerror("Ошибка", "Название не может быть пустым!")
                return

            deadline_str = entries['deadline'].get().strip()
            try:
                deadline = datetime.datetime.strptime(deadline_str, "%d.%m.%Y").date()
            except ValueError:
                messagebox.showerror("Ошибка", "Неверный формат даты! Используйте ДД.ММ.ГГГГ")
                return

            # Обновление задачи
            task.title = title
            task.description = entries['description'].get().strip()
            task.deadline = deadline
            task.priority = entries['priority'].get()
            task.category = entries['category'].get().strip()
            task.completed = completed_var.get()

            self.save_data()
            self.update_task_list()
            edit_window.destroy()
            messagebox.showinfo("Успех", "Задача обновлена!")

        # Кнопки
        btn_frame = tk.Frame(frame)
        btn_frame.grid(row=len(fields) + 2, column=0, columnspan=2, pady=10)

        tk.Button(btn_frame, text="Сохранить", command=save_edit).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Отмена", command=edit_window.destroy).pack(side=tk.LEFT, padx=5)

    def toggle_task(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Ошибка", "Выберите задачу!")
            return

        item = self.tree.item(selected[0])
        task_id = int(item['values'][0])
        task = next((t for t in self.tasks if t.id == task_id), None)

        if not task:
            messagebox.showerror("Ошибка", "Задача не найдена!")
            return

        task.completed = not task.completed
        self.save_data()
        self.update_task_list()

        status = "выполнена" if task.completed else "активна"
        messagebox.showinfo("Успех", f"Задача '{task.title}' отмечена как {status}!")

    def delete_task(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Ошибка", "Выберите задачу!")
            return

        item = self.tree.item(selected[0])
        task_id = int(item['values'][0])
        task = next((t for t in self.tasks if t.id == task_id), None)

        if not task:
            messagebox.showerror("Ошибка", "Задача не найдена!")
            return

        if messagebox.askyesno("Подтверждение", f"Вы уверены, что хотите удалить задачу '{task.title}'?"):
            self.tasks = [t for t in self.tasks if t.id != task_id]
            self.save_data()
            self.update_task_list()
            messagebox.showinfo("Успех", "Задача удалена!")

    def search_tasks(self):
        query = simpledialog.askstring("Поиск", "Введите текст для поиска:")
        if query:
            self.search_entry.delete(0, tk.END)
            self.search_entry.insert(0, query)
            self.search_tasks_real_time()

    def customize_interface(self):
        settings_window = tk.Toplevel(self)
        settings_window.title("Настройки")
        settings_window.geometry("400x300")

        frame = tk.Frame(settings_window, padx=10, pady=10)
        frame.pack(fill=tk.BOTH, expand=True)

        # Настройки сортировки
        tk.Label(frame, text="Сортировка по:", font=('Arial', 10, 'bold')).grid(row=0, column=0, sticky='w', pady=5)
        sort_var = tk.StringVar(value=self.settings.sort_by)
        sort_options = ttk.Combobox(frame, textvariable=sort_var,
                                    values=["deadline", "priority", "created_at"])
        sort_options.grid(row=0, column=1, sticky='ew', pady=5, padx=5)

        # Настройки темы
        tk.Label(frame, text="Тема:", font=('Arial', 10, 'bold')).grid(row=1, column=0, sticky='w', pady=5)
        theme_var = tk.StringVar(value=self.settings.theme)
        theme_options = ttk.Combobox(frame, textvariable=theme_var,
                                     values=["default", "dark"])
        theme_options.grid(row=1, column=1, sticky='ew', pady=5, padx=5)

        # Показывать завершенные задачи
        tk.Label(frame, text="Показывать завершенные:", font=('Arial', 10, 'bold')).grid(row=2, column=0, sticky='w',
                                                                                         pady=5)
        show_completed_var = tk.BooleanVar(value=self.settings.show_completed)
        tk.Checkbutton(frame, variable=show_completed_var).grid(row=2, column=1, sticky='w', pady=5)

        # Экспорт данных
        tk.Label(frame, text="Экспорт данных:", font=('Arial', 10, 'bold')).grid(row=3, column=0, sticky='w', pady=5)

        # Разделение колонок
        frame.columnconfigure(1, weight=1)

        def save_settings():
            self.settings.sort_by = sort_var.get()
            self.settings.theme = theme_var.get()
            self.settings.show_completed = show_completed_var.get()

            self.save_data()
            self.apply_theme()
            self.update_task_list()
            settings_window.destroy()
            messagebox.showinfo("Успех", "Настройки сохранены!")

        # Кнопки
        btn_frame = tk.Frame(frame)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=20)

        tk.Button(btn_frame, text="Сохранить", command=save_settings).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Отмена", command=settings_window.destroy).pack(side=tk.LEFT, padx=5)

    def check_deadlines(self):
        today = datetime.date.today()
        upcoming = []
        overdue = []

        for task in self.tasks:
            if task.completed:
                continue

            days_left = (task.deadline - today).days

            if days_left < 0:
                overdue.append((task, -days_left))
            elif days_left <= 3:
                upcoming.append((task, days_left))

        # Создание отчета
        report_window = tk.Toplevel(self)
        report_window.title("Проверка сроков задач")
        report_window.geometry("600x400")

        notebook = ttk.Notebook(report_window)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        if overdue:
            overdue_frame = tk.Frame(notebook)
            notebook.add(overdue_frame, text="Просроченные задачи")

            text = ScrolledText(overdue_frame)
            text.pack(fill=tk.BOTH, expand=True)

            for task, days in overdue:
                text.insert(tk.END,
                            f"⚠ {task.title} - просрочено на {days} дней\n"
                            f"   Категория: {task.category}, Приоритет: {task.priority}\n"
                            f"   Срок: {task.deadline.strftime('%d.%m.%Y')}\n\n")

        if upcoming:
            upcoming_frame = tk.Frame(notebook)
            notebook.add(upcoming_frame, text="Срочные задачи")

            text = ScrolledText(upcoming_frame)
            text.pack(fill=tk.BOTH, expand=True)

            for task, days in upcoming:
                text.insert(tk.END,
                            f"⏰ {task.title} - осталось {days} дней\n"
                            f"   Категория: {task.category}, Приоритет: {task.priority}\n"
                            f"   Срок: {task.deadline.strftime('%d.%m.%Y')}\n\n")

        if not overdue and not upcoming:
            messagebox.showinfo("Проверка сроков", "Все задачи в порядке! Нет просроченных или срочных задач.")

    def export_tasks(self):
        export_window = tk.Toplevel(self)
        export_window.title("Экспорт задач")
        export_window.geometry("400x200")

        frame = tk.Frame(export_window, padx=10, pady=10)
        frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(frame, text="Формат экспорта:", font=('Arial', 10, 'bold')).grid(row=0, column=0, sticky='w', pady=5)
        format_var = tk.StringVar(value="json")
        format_options = ttk.Combobox(frame, textvariable=format_var, values=["json", "txt"])
        format_options.grid(row=0, column=1, sticky='ew', pady=5, padx=5)

        tk.Label(frame, text="Что экспортировать:", font=('Arial', 10, 'bold')).grid(row=1, column=0, sticky='w',
                                                                                     pady=5)
        content_var = tk.StringVar(value="all")
        content_options = ttk.Combobox(frame, textvariable=content_var,
                                       values=["all", "active", "completed"])
        content_options.grid(row=1, column=1, sticky='ew', pady=5, padx=5)

        frame.columnconfigure(1, weight=1)

        def do_export():
            format_type = format_var.get()
            content_type = content_var.get()

            # Фильтрация задач
            if content_type == "active":
                tasks_to_export = [t for t in self.tasks if not t.completed]
            elif content_type == "completed":
                tasks_to_export = [t for t in self.tasks if t.completed]
            else:
                tasks_to_export = self.tasks

            if format_type == "json":
                filename = f"tasks_export_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump([task.to_dict() for task in tasks_to_export], f, indent=2, ensure_ascii=False)
            else:
                filename = f"tasks_export_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
                with open(filename, 'w', encoding='utf-8') as f:
                    for task in tasks_to_export:
                        status = "Выполнена" if task.completed else "Активна"
                        f.write(f"Задача: {task.title}\n")
                        f.write(f"Описание: {task.description}\n")
                        f.write(f"Категория: {task.category}\n")
                        f.write(f"Срок: {task.deadline.strftime('%d.%m.%Y')}\n")
                        f.write(f"Приоритет: {task.priority}\n")
                        f.write(f"Статус: {status}\n")
                        f.write(f"Создана: {task.created_at.strftime('%d.%m.%Y %H:%M')}\n")
                        f.write("-" * 40 + "\n\n")

            export_window.destroy()
            messagebox.showinfo("Успех", f"Задачи экспортированы в файл: {filename}")

        tk.Button(frame, text="Экспорт", command=do_export).grid(row=2, column=0, columnspan=2, pady=10)

    def show_statistics(self):
        total = len(self.tasks)
        completed = len([t for t in self.tasks if t.completed])
        active = total - completed

        priority_count = {
            'high': len([t for t in self.tasks if t.priority == 'high']),
            'medium': len([t for t in self.tasks if t.priority == 'medium']),
            'low': len([t for t in self.tasks if t.priority == 'low'])
        }

        # Категории
        categories = {}
        for task in self.tasks:
            if task.category in categories:
                categories[task.category] += 1
            else:
                categories[task.category] = 1

        # Просроченные
        today = datetime.date.today()
        overdue = len([t for t in self.tasks if not t.completed and t.deadline < today])

        stats_window = tk.Toplevel(self)
        stats_window.title("Статистика задач")
        stats_window.geometry("500x400")

        text = ScrolledText(stats_window)
        text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        text.insert(tk.END, "СТАТИСТИКА ЗАДАЧ\n")
        text.insert(tk.END, "=" * 50 + "\n\n")

        text.insert(tk.END, f"Всего задач: {total}\n")
        text.insert(tk.END, f"Активных: {active}\n")
        text.insert(tk.END, f"Завершенных: {completed}\n")
        text.insert(tk.END, f"Процент завершения: {completed / total * 100:.1f}%\n\n")

        text.insert(tk.END, f"Просроченных: {overdue}\n\n")

        text.insert(tk.END, "По приоритетам:\n")
        text.insert(tk.END, f"  Высокий: {priority_count['high']}\n")
        text.insert(tk.END, f"  Средний: {priority_count['medium']}\n")
        text.insert(tk.END, f"  Низкий: {priority_count['low']}\n\n")

        text.insert(tk.END, "По категориям:\n")
        for category, count in categories.items():
            text.insert(tk.END, f"  {category}: {count}\n")

        text.config(state=tk.DISABLED)


if __name__ == "__main__":
    app = TaskPlannerApp()
    app.mainloop()

