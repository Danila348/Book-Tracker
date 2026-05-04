import tkinter as tk
from tkinter import ttk, messagebox
import json
import os

DATA_FILE = "books.json"

class BookTrackerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("📚 Book Tracker")
        self.root.geometry("850x600")
        self.books = self.load_data()
        self.next_id = 1 if not self.books else max(b["id"] for b in self.books) + 1
        
        self.setup_ui()
        self.update_genre_filter()
        self.refresh_table()

    def setup_ui(self):
        # --- Форма добавления ---
        input_frame = ttk.LabelFrame(self.root, text="Добавить книгу")
        input_frame.pack(fill="x", padx=10, pady=5)

        fields = ["Название", "Автор", "Жанр", "Страницы"]
        self.entries = {}
        for i, field in enumerate(fields):
            ttk.Label(input_frame, text=field).grid(row=0, column=i, padx=8, pady=5, sticky="w")
            entry = ttk.Entry(input_frame, width=22)
            entry.grid(row=1, column=i, padx=8, pady=2)
            self.entries[field] = entry

        ttk.Button(input_frame, text="➕ Добавить книгу", command=self.add_book).grid(row=2, column=0, columnspan=4, pady=10)

        # --- Фильтры ---
        filter_frame = ttk.LabelFrame(self.root, text="Фильтрация списка")
        filter_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(filter_frame, text="Жанр:").grid(row=0, column=0, padx=5, sticky="w")
        self.genre_filter = ttk.Combobox(filter_frame, state="readonly", width=20)
        self.genre_filter.grid(row=1, column=0, padx=5)

        ttk.Label(filter_frame, text="Страниц > :").grid(row=0, column=1, padx=5, sticky="w")
        self.pages_filter = ttk.Entry(filter_frame, width=8)
        self.pages_filter.grid(row=1, column=1, padx=5)

        ttk.Button(filter_frame, text="Применить", command=self.apply_filter).grid(row=1, column=2, padx=5)
        ttk.Button(filter_frame, text="Сбросить", command=self.reset_filter).grid(row=1, column=3, padx=5)

        # --- Таблица ---
        table_frame = ttk.Frame(self.root)
        table_frame.pack(fill="both", expand=True, padx=10, pady=5)

        cols = ("ID", "Название", "Автор", "Жанр", "Страницы")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=18)
        for col in cols:
            width = 60 if col == "ID" else 140
            self.tree.heading(col, text=col)
            self.tree.column(col, width=width, anchor="center" if col == "ID" else "w")
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        scrollbar.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=scrollbar.set)

        # Удаление выделенной записи клавишей Delete
        self.tree.bind("<Delete>", self.delete_selected)

    def add_book(self):
        title = self.entries["Название"].get().strip()
        author = self.entries["Автор"].get().strip()
        genre = self.entries["Жанр"].get().strip()
        pages_str = self.entries["Страницы"].get().strip()

        # 1. Проверка на пустые поля
        if not all([title, author, genre, pages_str]):
            messagebox.showwarning("Ошибка ввода", "Все поля должны быть заполнены!")
            return

        # 2. Проверка количества страниц
        try:
            pages = int(pages_str)
            if pages <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка ввода", "Количество страниц должно быть целым положительным числом.")
            return

        book = {
            "id": self.next_id,
            "title": title,
            "author": author,
            "genre": genre,
            "pages": pages
        }
        self.books.append(book)
        self.next_id += 1
        
        self.save_data()
        self.clear_inputs()
        self.update_genre_filter()
        self.apply_filter()  # Обновляем таблицу с учётом текущих фильтров
        messagebox.showinfo("Успех", "Книга успешно добавлена в трекер!")

    def clear_inputs(self):
        for entry in self.entries.values():
            entry.delete(0, tk.END)

    def update_genre_filter(self):
        genres = sorted(set(b["genre"] for b in self.books))
        current = self.genre_filter.get()
        self.genre_filter["values"] = ["Все жанры"] + genres
        if current in self.genre_filter["values"]:
            self.genre_filter.set(current)
        else:
            self.genre_filter.set("Все жанры")

    def apply_filter(self):
        selected_genre = self.genre_filter.get()
        pages_str = self.pages_filter.get().strip()

        filtered = self.books[:]
        if selected_genre != "Все жанры":
            filtered = [b for b in filtered if b["genre"] == selected_genre]

        if pages_str:
            try:
                min_pages = int(pages_str)
                filtered = [b for b in filtered if b["pages"] > min_pages]
            except ValueError:
                messagebox.showerror("Ошибка фильтра", "Введите корректное число для страниц.")
                return

        self.refresh_table(filtered)

    def reset_filter(self):
        self.genre_filter.set("Все жанры")
        self.pages_filter.delete(0, tk.END)
        self.refresh_table()

    def refresh_table(self, data=None):
        for item in self.tree.get_children():
            self.tree.delete(item)
        display_data = data if data is not None else self.books
        for book in display_data:
            self.tree.insert("", "end", values=(book["id"], book["title"], book["author"], book["genre"], book["pages"]))

    def delete_selected(self, event=None):
        selected = self.tree.selection()
        if not selected:
            return
        if messagebox.askyesno("Подтверждение", "Удалить выбранные книги из списка и файла?"):
            ids_to_remove = {int(self.tree.item(item, "values")[0]) for item in selected}
            self.books = [b for b in self.books if b["id"] not in ids_to_remove]
            self.save_data()
            self.apply_filter()
            self.update_genre_filter()

    def load_data(self):
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                return []
        return []

    def save_data(self):
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(self.books, f, ensure_ascii=False, indent=2)
        except IOError as e:
            messagebox.showerror("Ошибка сохранения", f"Не удалось сохранить данные:\n{e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = BookTrackerApp(root)
    root.mainloop()