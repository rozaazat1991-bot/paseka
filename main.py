import os
import shutil
import sqlite3
import datetime
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.popup import Popup
from kivy.core.window import Window

Window.clearcolor = (0.95, 0.95, 0.93, 1)

DB_NAME = "paseka.db"
TOTAL_HIVES = 25

STATUS_COLORS = {
    "Обычный": (0.85, 0.93, 0.85, 1),
    "КАРАНТИН": (0.96, 0.72, 0.72, 1),
    "Донор": (0.75, 0.88, 0.98, 1),
    "На продажу": (0.98, 0.92, 0.72, 1),
}

def get_queen_color_short(year_str):
    if not year_str or not year_str.isdigit() or len(year_str) != 4:
        return ""
    d = int(year_str[-1])
    mapping = {
        1: "бел", 6: "бел",
        2: "жёл", 7: "жёл",
        3: "кра", 8: "кра",
        4: "зел", 9: "зел",
        5: "син", 0: "син"
    }
    return f" ({mapping[d]})"

class PasekaDB:
    def __init__(self, db_path=DB_NAME):
        self.db_path = db_path
        self.init_db()

    def connect(self):
        return sqlite3.connect(self.db_path)

    def init_db(self):
        conn = self.connect()
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS hives (
                cell_id INTEGER PRIMARY KEY,
                custom_num TEXT DEFAULT '',
                queen_year TEXT DEFAULT '',
                status TEXT DEFAULT 'Обычный',
                in_omshanik INTEGER DEFAULT 0
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cell_id INTEGER,
                created_at TEXT,
                note TEXT
            )
        """)
        for i in range(1, TOTAL_HIVES + 1):
            cur.execute("INSERT OR IGNORE INTO hives (cell_id) VALUES (?)", (i,))
        conn.commit()
        conn.close()

    def get_all_hives(self):
        conn = self.connect()
        cur = conn.cursor()
        cur.execute("SELECT cell_id, custom_num, queen_year, status, in_omshanik FROM hives ORDER BY cell_id")
        rows = cur.fetchall()
        conn.close()
        return rows

    def get_hive(self, cell_id):
        conn = self.connect()
        cur = conn.cursor()
        cur.execute("SELECT cell_id, custom_num, queen_year, status, in_omshanik FROM hives WHERE cell_id=?", (cell_id,))
        row = cur.fetchone()
        conn.close()
        return row

    def update_hive(self, cell_id, custom_num, queen_year, status, in_omshanik):
        conn = self.connect()
        cur = conn.cursor()
        cur.execute("""
            UPDATE hives
            SET custom_num=?, queen_year=?, status=?, in_omshanik=?
            WHERE cell_id=?
        """, (custom_num, queen_year, status, in_omshanik, cell_id))
        conn.commit()
        conn.close()

    def add_log(self, cell_id, note):
        conn = self.connect()
        cur = conn.cursor()
        now = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
        cur.execute("INSERT INTO logs (cell_id, created_at, note) VALUES (?, ?, ?)", (cell_id, now, note))
        conn.commit()
        conn.close()

    def get_logs(self, cell_id):
        conn = self.connect()
        cur = conn.cursor()
        cur.execute("SELECT created_at, note FROM logs WHERE cell_id=? ORDER BY id DESC", (cell_id,))
        rows = cur.fetchall()
        conn.close()
        return rows


class PasekaApp(App):
    def build(self):
        self.title = "Журнал пасеки v3.1"
        self.db = PasekaDB(os.path.join(self.user_data_dir, DB_NAME))
        self.selected_cell = 1

        self.root_layout = BoxLayout(orientation="vertical", padding=8, spacing=8)

        # Верхняя панель вкладок
        nav_bar = BoxLayout(size_hint_y=None, height=48, spacing=6)
        self.btn_tab_overview = Button(text="Обзор (25)", background_color=(0.2, 0.55, 0.3, 1), bold=True)
        self.btn_tab_hive = Button(text="Улей", background_color=(0.35, 0.35, 0.35, 1), bold=True)
        self.btn_tab_omshanik = Button(text="Омшаник", background_color=(0.35, 0.35, 0.35, 1), bold=True)

        self.btn_tab_overview.bind(on_release=lambda x: self.switch_tab("overview"))
        self.btn_tab_hive.bind(on_release=lambda x: self.switch_tab("hive"))
        self.btn_tab_omshanik.bind(on_release=lambda x: self.switch_tab("omshanik"))

        nav_bar.add_widget(self.btn_tab_overview)
        nav_bar.add_widget(self.btn_tab_hive)
        nav_bar.add_widget(self.btn_tab_omshanik)
        self.root_layout.add_widget(nav_bar)

        # Контейнер содержимого
        self.content_area = BoxLayout(orientation="vertical")
        self.root_layout.add_widget(self.content_area)

        # Нижняя панель резервной копии
        bottom_bar = BoxLayout(size_hint_y=None, height=42, spacing=6)
        btn_backup = Button(text="Резервная копия базы", background_color=(0.25, 0.45, 0.65, 1))
        btn_backup.bind(on_release=self.make_backup)
        bottom_bar.add_widget(btn_backup)
        self.root_layout.add_widget(bottom_bar)

        self.switch_tab("overview")
        return self.root_layout

    def switch_tab(self, tab_name):
        self.content_area.clear_widgets()
        self.btn_tab_overview.background_color = (0.2, 0.55, 0.3, 1) if tab_name == "overview" else (0.35, 0.35, 0.35, 1)
        self.btn_tab_hive.background_color = (0.2, 0.55, 0.3, 1) if tab_name == "hive" else (0.35, 0.35, 0.35, 1)
        self.btn_tab_omshanik.background_color = (0.2, 0.55, 0.3, 1) if tab_name == "omshanik" else (0.35, 0.35, 0.35, 1)

        if tab_name == "overview":
            self.build_overview_tab()
        elif tab_name == "hive":
            self.build_hive_tab()
        elif tab_name == "omshanik":
            self.build_omshanik_tab()

    def build_overview_tab(self):
        scroll = ScrollView()
        grid = GridLayout(cols=3, spacing=6, size_hint_y=None, padding=4)
        grid.bind(minimum_height=grid.setter("height"))

        hives = self.db.get_all_hives()
        for cell_id, custom_num, queen_year, status, in_omshanik in hives:
            title_line = f"Яч.{cell_id} | Улей №{custom_num}" if custom_num else f"Ячейка №{cell_id}"
            q_color = get_queen_color_short(queen_year)
            queen_line = f"Матка: {queen_year}{q_color}" if queen_year else "Матка: -"
            omsh_mark = " [ОМШ]" if in_omshanik else ""
            btn_text = f"{title_line}\n{queen_line}\n{status}{omsh_mark}"

            btn = Button(
                text=btn_text,
                size_hint_y=None,
                height=95,
                halign="center",
                valign="middle",
                color=(0.1, 0.1, 0.1, 1),
                background_normal="",
                background_color=STATUS_COLORS.get(status, (0.85, 0.93, 0.85, 1))
            )
            btn.bind(size=btn.setter("text_size"))
            btn.bind(on_release=lambda inst, cid=cell_id: self.open_hive_from_grid(cid))
            grid.add_widget(btn)

        scroll.add_widget(grid)
        self.content_area.add_widget(scroll)

    def open_hive_from_grid(self, cell_id):
        self.selected_cell = cell_id
        self.switch_tab("hive")

    def build_hive_tab(self):
        cell_id, custom_num, queen_year, status, in_omshanik = self.db.get_hive(self.selected_cell)

        box = BoxLayout(orientation="vertical", spacing=6, padding=4)

        # Выбор ячейки 1-25
        top_row = BoxLayout(size_hint_y=None, height=44, spacing=6)
        top_row.add_widget(Label(text="Ячейка:", color=(0.1, 0.1, 0.1, 1), size_hint_x=0.35, bold=True))
        spinner_cell = Spinner(
            text=str(cell_id),
            values=[str(i) for i in range(1, TOTAL_HIVES + 1)],
            size_hint_x=0.65
        )
        spinner_cell.bind(text=self.on_change_cell_spinner)
        top_row.add_widget(spinner_cell)
        box.add_widget(top_row)

        # Свой номер улья и год матки
        row_nums = BoxLayout(size_hint_y=None, height=44, spacing=6)
        self.input_custom_num = TextInput(text=custom_num, hint_text="Свой № улья (32, 60)", multiline=False)
        self.input_queen_year = TextInput(text=queen_year, hint_text="Год матки (2025)", multiline=False, input_filter="int")
        row_nums.add_widget(self.input_custom_num)
        row_nums.add_widget(self.input_queen_year)
        box.add_widget(row_nums)

        # Статус и омшаник
        row_status = BoxLayout(size_hint_y=None, height=44, spacing=6)
        self.spinner_status = Spinner(
            text=status,
            values=list(STATUS_COLORS.keys()),
            size_hint_x=0.55
        )
        self.omsh_state = bool(in_omshanik)
        self.btn_omsh = Button(
            text="В омшанике: ДА" if self.omsh_state else "В омшанике: НЕТ",
            size_hint_x=0.45,
            background_color=(0.2, 0.5, 0.7, 1) if self.omsh_state else (0.5, 0.5, 0.5, 1)
        )
        self.btn_omsh.bind(on_release=self.toggle_omsh)
        row_status.add_widget(self.spinner_status)
        row_status.add_widget(self.btn_omsh)
        box.add_widget(row_status)

        # Кнопка сохранения параметров улья
        btn_save_hive = Button(text="Сохранить параметры ячейки", size_hint_y=None, height=44, background_color=(0.2, 0.6, 0.3, 1), bold=True)
        btn_save_hive.bind(on_release=self.save_hive_params)
        box.add_widget(btn_save_hive)

        # Быстрые кнопки осмотра
        quick_row = BoxLayout(size_hint_y=None, height=40, spacing=4)
        for q_text in ["Матка ок", "Дал сироп", "Расширил", "Обработка"]:
            qb = Button(text=q_text, font_size="13sp")
            qb.bind(on_release=lambda inst, t=q_text: self.quick_note(t))
            quick_row.add_widget(qb)
        box.add_widget(quick_row)

        # Поле новой заметки
        note_row = BoxLayout(size_hint_y=None, height=44, spacing=6)
        self.input_note = TextInput(hint_text="Новая запись в журнал...", multiline=False)
        btn_add_note = Button(text="Добавить", size_hint_x=0.35, background_color=(0.25, 0.5, 0.75, 1))
        btn_add_note.bind(on_release=self.add_custom_note)
        note_row.add_widget(self.input_note)
        note_row.add_widget(btn_add_note)
        box.add_widget(note_row)

        # История записей
        scroll_logs = ScrollView()
        self.logs_label = Label(
            text=self.format_logs_text(cell_id),
            size_hint_y=None,
            halign="left",
            valign="top",
            color=(0.1, 0.1, 0.1, 1),
            padding=(6, 6)
        )
        self.logs_label.bind(width=lambda inst, val: setattr(inst, "text_size", (val, None)))
        self.logs_label.bind(texture_size=lambda inst, val: setattr(inst, "height", val[1]))
        scroll_logs.add_widget(self.logs_label)
        box.add_widget(scroll_logs)

        self.content_area.add_widget(box)

    def on_change_cell_spinner(self, spinner, text):
        self.selected_cell = int(text)
        self.switch_tab("hive")

    def toggle_omsh(self, instance):
        self.omsh_state = not self.omsh_state
        self.btn_omsh.text = "В омшанике: ДА" if self.omsh_state else "В омшанике: НЕТ"
        self.btn_omsh.background_color = (0.2, 0.5, 0.7, 1) if self.omsh_state else (0.5, 0.5, 0.5, 1)

    def save_hive_params(self, instance):
        c_num = self.input_custom_num.text.strip()
        q_year = self.input_queen_year.text.strip()
        st = self.spinner_status.text
        self.db.update_hive(self.selected_cell, c_num, q_year, st, 1 if self.omsh_state else 0)
        self.show_popup("Сохранено", f"Данные ячейки №{self.selected_cell} обновлены.")

    def quick_note(self, text):
        c_num = self.input_custom_num.text.strip()
        prefix = f"[Улей №{c_num}] " if c_num else ""
        self.db.add_log(self.selected_cell, prefix + text)
        self.logs_label.text = self.format_logs_text(self.selected_cell)

    def add_custom_note(self, instance):
        txt = self.input_note.text.strip()
        if not txt:
            return
        c_num = self.input_custom_num.text.strip()
        prefix = f"[Улей №{c_num}] " if c_num else ""
        self.db.add_log(self.selected_cell, prefix + txt)
        self.input_note.text = ""
        self.logs_label.text = self.format_logs_text(self.selected_cell)

    def format_logs_text(self, cell_id):
        logs = self.db.get_logs(cell_id)
        if not logs:
            return "Записей по этой ячейке пока нет."
        return "\n".join([f"[{dt}] {note}" for dt, note in logs])

    def build_omshanik_tab(self):
        box = BoxLayout(orientation="vertical", spacing=6, padding=6)
        hives = self.db.get_all_hives()
        in_list = [h for h in hives if h[4] == 1]

        header = Label(
            text=f"Ульев в омшанике: {len(in_list)} из {TOTAL_HIVES}",
            size_hint_y=None,
            height=40,
            color=(0.1, 0.1, 0.1, 1),
            bold=True
        )
        box.add_widget(header)

        scroll = ScrollView()
        list_box = BoxLayout(orientation="vertical", spacing=6, size_hint_y=None)
        list_box.bind(minimum_height=list_box.setter("height"))

        if not in_list:
            list_box.add_widget(Label(text="В омшанике пока нет ни одного улья.", size_hint_y=None, height=40, color=(0.3, 0.3, 0.3, 1)))
        else:
            for cell_id, custom_num, queen_year, status, _ in in_list:
                u_str = f" (Улей №{custom_num})" if custom_num else ""
                q_str = f" | Матка: {queen_year}" if queen_year else ""
                btn = Button(
                    text=f"Ячейка №{cell_id}{u_str}{q_str} — {status}",
                    size_hint_y=None,
                    height=48,
                    background_color=(0.25, 0.5, 0.7, 1)
                )
                btn.bind(on_release=lambda inst, cid=cell_id: self.open_hive_from_grid(cid))
                list_box.add_widget(btn)

        scroll.add_widget(list_box)
        box.add_widget(scroll)
        self.content_area.add_widget(box)

    def make_backup(self, instance):
        src = os.path.join(self.user_data_dir, DB_NAME)
        now = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        dst = os.path.join(self.user_data_dir, f"paseka_backup_{now}.db")
        if os.path.exists(src):
            shutil.copy2(src, dst)
            self.show_popup("Резервная копия", f"База сохранена:\n{dst}")
        else:
            self.show_popup("Ошибка", "Файл базы данных пока не создан.")

    def show_popup(self, title, message):
        content = BoxLayout(orientation="vertical", padding=10, spacing=10)
        lbl = Label(text=message, halign="center")
        btn = Button(text="ОК", size_hint_y=None, height=40)
        content.add_widget(lbl)
        content.add_widget(btn)
        popup = Popup(title=title, content=content, size_hint=(0.8, 0.4))
        btn.bind(on_release=popup.dismiss)
        popup.open()


if __name__ == "__main__":
    PasekaApp().run()
