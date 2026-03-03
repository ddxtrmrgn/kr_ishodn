import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import copy

class GUIEditor:
    def __init__(self, root):  # Инициализация главного окна
        self.root = root
        self.root.title("КР РЕДАКТОР")
        self.root.geometry("1300x850")
        
        # Хранилища данных программы
        self.widgets = []           # Список всех виджетов
        self.selected_widget = None # Выделенный виджет
        self.dragged_widget = None  # Перетаскиваемый виджет
        self.drag_start = {}        # Начальная точка drag
        self.undo_stack = []        # Стек для Undo
        
        self.setup_ui()  # Создание интерфейса
    
    def setup_ui(self):  # Создание интерфейса
        # Создание верхней панели инструментов
        toolbar = ttk.Frame(self.root)
        toolbar.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)
        
        ttk.Button(toolbar, text="+ Кнопка", command=self.add_button).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="Текст", command=self.add_label).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="<- Назад", command=self.undo).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="- Удалить", command=self.delete_selected).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="Сохранить", command=self.save_json).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="Загрузить", command=self.load_json).pack(side=tk.LEFT, padx=5)
        
        # Основной холст для виджетов
        self.canvas = tk.Canvas(self.root, bg="white", width=1250, height=650)
        self.canvas.pack(pady=10, padx=10, fill=tk.BOTH, expand=True)
        self.canvas.bind("<Button-3>", self.right_click_canvas)  # ПКМ по пустому месту
        
        # Панель редактирования текста (скрыта изначально)
        self.properties_frame = ttk.LabelFrame(self.root, text="Редактировать текст")
        self.properties_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=5)
        self.properties_frame.pack_forget()
        
        ttk.Label(self.properties_frame, text="Текст:").pack(side=tk.LEFT, padx=5)
        self.text_entry = ttk.Entry(self.properties_frame, width=50)  # Поле ввода текста
        self.text_entry.pack(side=tk.LEFT, padx=5)
        self.text_entry.bind('<Return>', self.apply_text)  # Enter = применить
        
        ttk.Button(self.properties_frame, text="OK", command=self.apply_text).pack(side=tk.LEFT, padx=5)
        ttk.Button(self.properties_frame, text="Отмена", command=self.hide_properties).pack(side=tk.LEFT, padx=5)
    
    def add_button(self):  # Создание кнопки
        widget = tk.Button(self.canvas, text="Кнопка", bg="#4CAF50", fg="white", 
                          font=("Arial", 10, "bold"), width=12, height=1)
        self.add_widget(widget, "button")
    
    def add_label(self):  # Создание текстового блока
        widget = tk.Label(self.canvas, text="Метка", bg="#B421F3", fg="white", 
                         font=("Arial", 11), padx=20, pady=8)
        self.add_widget(widget, "label")
    
    def add_widget(self, widget, wtype):  # Добавление виджета на холст
        # Расчет позиции нового виджета
        x = 150 + len(self.widgets) * 60
        y = 150 + (len(self.widgets) // 4) * 70
        
        canvas_id = self.canvas.create_window(x, y, window=widget, tags="widget")
        self.bind_widget_events(widget, canvas_id)  # Привязка событий мыши
        
        # Сохранение информации о виджете
        widget_info = {'id': canvas_id, 'widget': widget, 'type': wtype, 
                      'x': x, 'y': y, 'text': widget.cget('text')}
        self.widgets.append(widget_info)
        self.save_state()  # Сохранение состояния для Undo
    
    def bind_widget_events(self, widget, canvas_id):  # Привязка событий мыши к виджету
        def on_left_click(event):  # ЛКМ - начало перетаскивания
            self.dragged_widget = canvas_id
            self.drag_start = {'x': event.x, 'y': event.y}
            self.select_widget(canvas_id)  # Выделение для редактирования
        
        def on_drag(event):  # Перетаскивание виджета
            if self.dragged_widget:
                dx = event.x - self.drag_start['x']
                dy = event.y - self.drag_start['y']
                self.canvas.move(self.dragged_widget, dx, dy)  # Перемещение
                self.drag_start = {'x': event.x, 'y': event.y}
        
        def on_right_click(event):  # ПКМ - редактирование текста
            self.select_widget(canvas_id)
        
        # Привязка событий непосредственно к виджету
        widget.bind("<Button-1>", on_left_click)     # ЛКМ
        widget.bind("<B1-Motion>", on_drag)          # Перетаскивание
        widget.bind("<Button-3>", on_right_click)    # ПКМ
    
    def right_click_canvas(self, event):  # ПКМ по пустому месту холста
        self.selected_widget = None
        self.hide_properties()
    
    def select_widget(self, canvas_id):  # Выделение виджета
        for w_info in self.widgets:
            if w_info['id'] == canvas_id:
                self.selected_widget = w_info
                self.show_properties(w_info['text'])
                return
    
    def show_properties(self, current_text):  # Показать панель редактирования
        self.properties_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=5)
        self.text_entry.delete(0, tk.END)
        self.text_entry.insert(0, current_text)
        self.text_entry.focus()  # Фокус на поле ввода
    
    def hide_properties(self):  # Скрыть панель редактирования
        self.properties_frame.pack_forget()
        self.selected_widget = None
    
    def apply_text(self, event=None):  # Применить новый текст
        if self.selected_widget and self.text_entry.get().strip():
            new_text = self.text_entry.get().strip()
            self.selected_widget['widget'].config(text=new_text)  # Изменение текста
            self.selected_widget['text'] = new_text
            self.save_state()
    
    def delete_selected(self):  # Удаление выделенного виджета
        if self.selected_widget:
            self.canvas.delete(self.selected_widget['id'])
            self.widgets.remove(self.selected_widget)
            self.hide_properties()
            self.save_state()
    
    def save_state(self):  # Сохранение состояния для Undo
        state = []
        for w in self.widgets:
            coords = self.canvas.coords(w['id'])
            state.append({'type': w['type'], 'x': coords[0], 'y': coords[1], 
                         'text': w['widget'].cget('text')})
        self.undo_stack.append(copy.deepcopy(state))  # Глубокая копия
        if len(self.undo_stack) > 20:  # Ограничение стека
            self.undo_stack.pop(0)
    
    def undo(self):  # Отмена последнего действия
        if len(self.undo_stack) > 1:
            self.undo_stack.pop()  # Удаляем текущее состояние
            prev_state = self.undo_stack[-1]  # Берем предыдущее
            
            self.canvas.delete("all")  # Очищаем холст
            self.widgets.clear()
            
            # Восстанавливаем виджеты из предыдущего состояния
            for item in prev_state:
                if item['type'] == 'button':
                    widget = tk.Button(self.canvas, text=item['text'], bg="#4CAF50", 
                                     fg="white", font=("Arial", 10, "bold"), width=12, height=1)
                else:
                    widget = tk.Label(self.canvas, text=item['text'], bg="#B421F3", 
                                    fg="white", font=("Arial", 11), padx=20, pady=8)
                
                canvas_id = self.canvas.create_window(item['x'], item['y'], window=widget, tags="widget")
                self.bind_widget_events(widget, canvas_id)
                
                widget_info = {'id': canvas_id, 'widget': widget, 'type': item['type'], 
                             'x': item['x'], 'y': item['y'], 'text': item['text']}
                self.widgets.append(widget_info)
    
    def save_json(self):  # Сохранение в JSON файл
        if not self.widgets:
            messagebox.showwarning("Пусто", "Добавьте виджеты!")
            return
        data = []
        for w in self.widgets:
            coords = self.canvas.coords(w['id'])
            data.append({'type': w['type'], 'x': coords[0], 'y': coords[1], 'text': w['text']})
        
        filename = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")])
        if filename:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            messagebox.showinfo("Сохранено!", f"Файл: {filename}")
    
    def load_json(self):  # Загрузка из JSON файла
        filename = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if filename:
            try:
                self.canvas.delete("all")
                self.widgets.clear()
                with open(filename, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                for item in data:
                    if item['type'] == 'button':
                        widget = tk.Button(self.canvas, text=item['text'], bg="#4CAF50", 
                                         fg="white", font=("Arial", 10, "bold"), width=12, height=1)
                    else:
                        widget = tk.Label(self.canvas, text=item['text'], bg="#B421F3", 
                                        fg="white", font=("Arial", 11), padx=20, pady=8)
                    
                    canvas_id = self.canvas.create_window(item['x'], item['y'], window=widget, tags="widget")
                    self.bind_widget_events(widget, canvas_id)
                    
                    self.widgets.append({'id': canvas_id, 'widget': widget, 'type': item['type'], 
                                       'x': item['x'], 'y': item['y'], 'text': item['text']})
                self.save_state()
                messagebox.showinfo("Загружено!", f"Файл: {filename}")
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

if __name__ == "__main__":  # Запуск программы
    root = tk.Tk()
    app = GUIEditor(root)
    root.mainloop()
