import os
import sqlite3
import shutil
from datetime import datetime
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
from kivy.metrics import dp
from kivy.graphics import Color, Rectangle

Window.clearcolor = (0.91, 0.94, 0.96, 1)

C_BG = (0.91, 0.94, 0.96, 1)
C_HEADER = (0.18, 0.36, 0.50, 1)
C_TAB_ACTIVE = (0.20, 0.56, 0.34, 1)
C_TAB_INACTIVE = (0.34, 0.44, 0.52, 1)
C_CARD_FREE = (0.83, 0.87, 0.90, 1)
C_CARD_USED = (0.72, 0.90, 0.76, 1)
C_CARD_OMSH = (0.74, 0.86, 0.95, 1)
C_BTN_PRIMARY = (0.18, 0.52, 0.74, 1)
C_BTN_SUCCESS = (0.20, 0.58, 0.35, 1)
C_BTN_DANGER = (0.76, 0.26, 0.26, 1)
C_TEXT_DARK = (0.10, 0.14, 0.18, 1)
C_TEXT_LIGHT = (1, 1, 1, 1)

TOTAL_CELLS = 100

QUEEN_COLORS = {
    "Без метки": (0.78, 0.82, 0.85, 1),
    "Белый (1/6)": (0.96, 0.96, 0.96, 1),
    "Жёлтый (2/7)": (0.98, 0.88, 0.35, 1),
    "Красный (3/8)": (0.94, 0.45, 0.45, 1),
    "Зелёный (4/9)": (0.50, 0.86, 0.56, 1),
    "Синий (5/0)": (0.48, 0.74, 0.96, 1),
}

STATUS_LIST = [
    "Норма",
    "Требует осмотра",
    "Маточники / Роевое",
    "Безматочная",
    "Слабая семья",
    "Лечение",
    "Медовик",
]

class StyledBox(BoxLayout):
    def __init__(self, bg_color=C_BG, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            self._color = Color(*bg_color)
            self._rect = Rectangle(size=self.size, pos=self.pos)
        self.bind(size=self._update_rect, pos=self._update_rect)

    def _update_rect(self, instance, value):
        self._rect.pos = instance.pos
        self._rect.size = instance.size

class FlatButton(Button):
    def __init__(self, bg_color=C_BTN_PRIMARY, text_color=C_TEXT_LIGHT, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = bg_color
        self.color = text_color
        self.bold = True

class PasekaDB:
    def __init__(self, db_path):
        self.db_path = db_path
        self.conn = sqlite3.connect(self.db_path)
        self.create_tables()

    def create_tables(self):
        cur = self.conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS hives (
                cell_id INTEGER PRIMARY KEY,
                hive_num TEXT DEFAULT '',
                queen_year TEXT DEFAULT '',
                queen_color TEXT DEFAULT 'Без метки',
                status TEXT DEFAULT 'Норма',
                notes TEXT DEFAULT '',
                updated_at TEXT DEFAULT ''
            )
        """)
        for i in range(1, TOTAL_CELLS + 1):
            cur.execute("INSERT OR IGNORE INTO hives (cell_id) VALUES (?)", (i,))

        cur.execute("""
            CREATE TABLE IF NOT EXISTS omshanik_cells (
                slot_id INTEGER PRIMARY KEY,
                hive_num TEXT DEFAULT '',
                frames INTEGER DEFAULT 0,
                updated_at TEXT DEFAULT ''
            )
        """)
        for i in range(1, TOTAL_CELLS + 1):
            cur.execute("INSERT OR IGNORE INTO omshanik_cells (slot_id) VALUES (?)", (i,))

        cur.execute("""
            CREATE TABLE IF NOT EXISTS omshanik_temp (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                temp_val TEXT,
                recorded_at TEXT
            )
        """)
        self.conn.commit()

    def get_all_hives(self):
        cur = self.conn.cursor()
        cur.execute("SELECT cell_id, hive_num, queen_year, queen_color, status, notes, updated_at FROM hives ORDER BY cell_id")
        return cur.fetchall()

    def get_hive(self, cell_id):
        cur = self.conn.cursor()
        cur.execute("SELECT cell_id, hive_num, queen_year, queen_color, status, notes, updated_at FROM hives WHERE cell_id=?", (cell_id,))
        return cur.fetchone()

    def save_hive(self, cell_id, hive_num, queen_year, queen_color, status, notes):
        now = datetime.now().strftime("%d.%m.%Y %H:%M")
        cur = self.conn.cursor()
        cur.execute("""
            UPDATE hives
            SET hive_num=?, queen_year=?, queen_color=?, status=?, notes=?, updated_at=?
            WHERE cell_id=?
        """, (hive_num.strip(), queen_year.strip(), queen_color, status, notes.strip(), now, cell_id))
        self.conn.commit()

    def clear_hive(self, cell_id):
        cur = self.conn.cursor()
        cur.execute("""
            UPDATE hives
            SET hive_num='', queen_year='', queen_color='Без метки', status='Норма', notes='', updated_at=''
            WHERE cell_id=?
        """, (cell_id,))
        self.conn.commit()

    def get_all_omshanik(self):
        cur = self.conn.cursor()
        cur.execute("SELECT slot_id, hive_num, frames, updated_at FROM omshanik_cells ORDER BY slot_id")
        return cur.fetchall()

    def get_omshanik_slot(self, slot_id):
        cur = self.conn.cursor()
        cur.execute("SELECT slot_id, hive_num, frames, updated_at FROM omshanik_cells WHERE slot_id=?", (slot_id,))
        return cur.fetchone()

    def save_omshanik_slot(self, slot_id, hive_num, frames):
        now = datetime.now().strftime("%d.%m.%Y")
        cur = self.conn.cursor()
        cur.execute("""
            UPDATE omshanik_cells
            SET hive_num=?, frames=?, updated_at=?
            WHERE slot_id=?
        """, (hive_num.strip(), int(frames), now, slot_id))
        self.conn.commit()

    def clear_omshanik_slot(self, slot_id):
        cur = self.conn.cursor()
        cur.execute("""
            UPDATE omshanik_cells
            SET hive_num='', frames=0, updated_at=''
            WHERE slot_id=?
        """, (slot_id,))
        self.conn.commit()

    def add_temp(self, temp_val):
        now = datetime.now().strftime("%d.%m.%Y %H:%M")
        cur = self.conn.cursor()
        cur.execute("INSERT INTO omshanik_temp (temp_val, recorded_at) VALUES (?, ?)", (temp_val.strip(), now))
        self.conn.commit()

    def get_temps(self, limit=15):
        cur = self.conn.cursor()
        cur.execute("SELECT id, temp_val, recorded_at FROM omshanik_temp ORDER BY id DESC LIMIT ?", (limit,))
        return cur.fetchall()

class PasekaApp(App):
    def build(self):
        self.title = "Журнал пасеки (100)"
        data_dir = self.user_data_dir
        os.makedirs(data_dir, exist_ok=True)
        self.db_path = os.path.join(data_dir, "paseka_100.db")
        self.db = PasekaDB(self.db_path)
        self.selected_cell = 1

        root = StyledBox(bg_color=C_BG, orientation="vertical", padding=dp(8), spacing=dp(6))

        header = StyledBox(bg_color=C_HEADER, size_hint_y=None, height=dp(46), padding=[dp(10), 0])
        header.add_widget(Label(
            text="ЖУРНАЛ ПАСЕКИ (100)",
            bold=True,
            font_size="18sp",
            color=C_TEXT_LIGHT,
            halign="left",
            valign="middle"
        ))
        root.add_widget(header)

        tabs = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        self.btn_tab_grid = FlatButton(text="Обзор (100)", bg_color=C_TAB_ACTIVE, font_size="15sp")
        self.btn_tab_hive = FlatButton(text="Улей", bg_color=C_TAB_INACTIVE, font_size="15sp")
        self.btn_tab_omsh = FlatButton(text="Омшаник", bg_color=C_TAB_INACTIVE, font_size="15sp")

        self.btn_tab_grid.bind(on_release=lambda x: self.switch_tab("grid"))
        self.btn_tab_hive.bind(on_release=lambda x: self.switch_tab("hive"))
        self.btn_tab_omsh.bind(on_release=lambda x: self.switch_tab("omsh"))

        tabs.add_widget(self.btn_tab_grid)
        tabs.add_widget(self.btn_tab_hive)
        tabs.add_widget(self.btn_tab_omsh)
        root.add_widget(tabs)

        self.content = BoxLayout(orientation="vertical")
        root.add_widget(self.content)

        footer = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
        btn_backup = FlatButton(text="Резервная копия базы", bg_color=C_TAB_INACTIVE, font_size="14sp")
        btn_backup.bind(on_release=self.make_backup)
        footer.add_widget(btn_backup)
        root.add_widget(footer)

        self.switch_tab("grid")
        return root

    def switch_tab(self, tab_name):
        self.btn_tab_grid.background_color = C_TAB_ACTIVE if tab_name == "grid" else C_TAB_INACTIVE
        self.btn_tab_hive.background_color = C_TAB_ACTIVE if tab_name == "hive" else C_TAB_INACTIVE
        self.btn_tab_omsh.background_color = C_TAB_ACTIVE if tab_name == "omsh" else C_TAB_INACTIVE

        self.content.clear_widgets()
        if tab_name == "grid":
            self.build_grid_view()
        elif tab_name == "hive":
            self.build_hive_view(self.selected_cell)
        elif tab_name == "omsh":
            self.build_omshanik_view()

    def build_grid_view(self):
        hives = self.db.get_all_hives()
        active_count = sum(1 for h in hives if h[1])

        info_bar = StyledBox(bg_color=(0.82, 0.88, 0.92, 1), size_hint_y=None, height=dp(36), padding=[dp(8), 0])
        info_bar.add_widget(Label(
            text=f"Занято мест: {active_count} из {TOTAL_CELLS} (нажмите на ячейку)",
            color=C_TEXT_DARK,
            bold=True,
            font_size="14sp"
        ))
        self.content.add_widget(info_bar)

        scroll = ScrollView()
        grid = GridLayout(cols=3, spacing=dp(6), padding=[0, dp(6), 0, dp(6)], size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))

        for cell_id, hive_num, queen_year, queen_color, status, notes, updated_at in hives:
            if hive_num:
                bg = QUEEN_COLORS.get(queen_color, C_CARD_USED)
                if queen_color == "Без метки":
                    bg = C_CARD_USED
                yr = f" ({queen_year})" if queen_year else ""
                st = status if status != "Норма" else "Норма"
                txt = f"Место #{cell_id}\nУлей №{hive_num}{yr}\n{st}"
            else:
                bg = C_CARD_FREE
                txt = f"Место #{cell_id}\n— свободно —"

            btn = FlatButton(
                text=txt,
                bg_color=bg,
                text_color=C_TEXT_DARK,
                size_hint_y=None,
                height=dp(86),
                font_size="13sp",
                halign="center",
                valign="middle"
            )
            btn.bind(size=lambda instance, val: setattr(instance, "text_size", (val[0] - dp(8), None)))
            btn.bind(on_release=lambda x, cid=cell_id: self.open_hive_editor(cid))
            grid.add_widget(btn)

        scroll.add_widget(grid)
        self.content.add_widget(scroll)

    def open_hive_editor(self, cell_id):
        self.selected_cell = cell_id
        self.switch_tab("hive")

    def build_hive_view(self, cell_id):
        hive = self.db.get_hive(cell_id)
        _, hive_num, queen_year, queen_color, status, notes, updated_at = hive

        scroll = ScrollView()
        form = BoxLayout(orientation="vertical", spacing=dp(8), padding=[dp(4), dp(6)], size_hint_y=None)
        form.bind(minimum_height=form.setter("height"))

        nav = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        btn_prev = FlatButton(text="< Пред.", bg_color=C_TAB_INACTIVE, size_hint_x=0.28)
        btn_prev.bind(on_release=lambda x: self.open_hive_editor(TOTAL_CELLS if cell_id == 1 else cell_id - 1))
        lbl_title = Label(text=f"Место #{cell_id}", bold=True, font_size="17sp", color=C_TEXT_DARK, size_hint_x=0.44)
        btn_next = FlatButton(text="След. >", bg_color=C_TAB_INACTIVE, size_hint_x=0.28)
        btn_next.bind(on_release=lambda x: self.open_hive_editor(1 if cell_id == TOTAL_CELLS else cell_id + 1))
        nav.add_widget(btn_prev)
        nav.add_widget(lbl_title)
        nav.add_widget(btn_next)
        form.add_widget(nav)

        form.add_widget(Label(text="Номер улья (ваш номер):", color=C_TEXT_DARK, bold=True, size_hint_y=None, height=dp(24)))
        inp_num = TextInput(text=hive_num, multiline=False, font_size="16sp", size_hint_y=None, height=dp(42))
        form.add_widget(inp_num)

        form.add_widget(Label(text="Год матки (например, 2025):", color=C_TEXT_DARK, bold=True, size_hint_y=None, height=dp(24)))
        inp_year = TextInput(text=queen_year, multiline=False, font_size="16sp", size_hint_y=None, height=dp(42))
        form.add_widget(inp_year)

        form.add_widget(Label(text="Цвет метки матки:", color=C_TEXT_DARK, bold=True, size_hint_y=None, height=dp(24)))
        sp_color = Spinner(
            text=queen_color if queen_color in QUEEN_COLORS else "Без метки",
            values=list(QUEEN_COLORS.keys()),
            size_hint_y=None,
            height=dp(44),
            background_normal="",
            background_color=C_TAB_INACTIVE,
            color=C_TEXT_LIGHT,
            font_size="15sp"
        )
        form.add_widget(sp_color)

        form.add_widget(Label(text="Состояние / Статус семьи:", color=C_TEXT_DARK, bold=True, size_hint_y=None, height=dp(24)))
        sp_status = Spinner(
            text=status if status in STATUS_LIST else "Норма",
            values=STATUS_LIST,
            size_hint_y=None,
            height=dp(44),
            background_normal="",
            background_color=C_TAB_INACTIVE,
            color=C_TEXT_LIGHT,
            font_size="15sp"
        )
        form.add_widget(sp_status)

        form.add_widget(Label(text="Заметки по осмотру (рамки, расплод, корм):", color=C_TEXT_DARK, bold=True, size_hint_y=None, height=dp(24)))
        inp_notes = TextInput(text=notes, multiline=True, font_size="15sp", size_hint_y=None, height=dp(110))
        form.add_widget(inp_notes)

        if updated_at:
            form.add_widget(Label(text=f"Обновлено: {updated_at}", color=(0.3, 0.38, 0.45, 1), font_size="13sp", size_hint_y=None, height=dp(24)))

        btns = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
        btn_save = FlatButton(text="Сохранить", bg_color=C_BTN_SUCCESS, font_size="16sp")
        btn_clear = FlatButton(text="Очистить место", bg_color=C_BTN_DANGER, font_size="15sp")

        def do_save(instance):
            self.db.save_hive(cell_id, inp_num.text, inp_year.text, sp_color.text, sp_status.text, inp_notes.text)
            self.show_msg("Сохранено", f"Данные для места #{cell_id} записаны.")
            self.switch_tab("grid")

        def do_clear(instance):
            self.db.clear_hive(cell_id)
            self.show_msg("Очищено", f"Место #{cell_id} освобождено.")
            self.switch_tab("grid")

        btn_save.bind(on_release=do_save)
        btn_clear.bind(on_release=do_clear)
        btns.add_widget(btn_save)
        btns.add_widget(btn_clear)
        form.add_widget(btns)

        scroll.add_widget(form)
        self.content.add_widget(scroll)

    def build_omshanik_view(self):
        slots = self.db.get_all_omshanik()
        temps = self.db.get_temps(limit=10)

        families_count = sum(1 for s in slots if s[1])
        total_frames = sum(s[2] for s in slots if s[1])

        summary = StyledBox(bg_color=(0.78, 0.88, 0.96, 1), size_hint_y=None, height=dp(40), padding=[dp(8), 0])
        summary.add_widget(Label(
            text=f"Зимует семей: {families_count} | Всего рамок: {total_frames}",
            color=C_TEXT_DARK,
            bold=True,
            font_size="15sp"
        ))
        self.content.add_widget(summary)

        temp_bar = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6), padding=[0, dp(4), 0, 0])
        last_t = f"Посл: {temps[0][1]} °C ({temps[0][2]})" if temps else "Замеров нет"
        inp_temp = TextInput(hint_text="Темп. °C (напр. +2.5)", multiline=False, font_size="15sp", size_hint_x=0.45)
        btn_add_t = FlatButton(text="Записать °C", bg_color=C_BTN_PRIMARY, font_size="14sp", size_hint_x=0.30)
        btn_hist_t = FlatButton(text="История", bg_color=C_TAB_INACTIVE, font_size="14sp", size_hint_x=0.25)

        def save_t(instance):
            if inp_temp.text.strip():
                self.db.add_temp(inp_temp.text)
                self.switch_tab("omsh")

        def show_t_hist(instance):
            t_list = self.db.get_temps(limit=20)
            lines = [f"{r[2]}  —  {r[1]} °C" for r in t_list] if t_list else ["Замеров температуры пока нет."]
            self.show_msg("Температура в омшанике", "\n".join(lines))

        btn_add_t.bind(on_release=save_t)
        btn_hist_t.bind(on_release=show_t_hist)
        temp_bar.add_widget(inp_temp)
        temp_bar.add_widget(btn_add_t)
        temp_bar.add_widget(btn_hist_t)
        self.content.add_widget(temp_bar)

        lbl_last_t = Label(text=last_t, color=C_TEXT_DARK, font_size="13sp", bold=True, size_hint_y=None, height=dp(24))
        self.content.add_widget(lbl_last_t)

        scroll = ScrollView()
        grid = GridLayout(cols=3, spacing=dp(6), padding=[0, dp(4), 0, dp(6)], size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))

        for slot_id, hive_num, frames, updated_at in slots:
            if hive_num:
                bg = C_CARD_OMSH
                txt = f"Место #{slot_id}\nУлей №{hive_num}\nРамок: {frames}"
            else:
                bg = C_CARD_FREE
                txt = f"Место #{slot_id}\n— пусто —"

            btn = FlatButton(
                text=txt,
                bg_color=bg,
                text_color=C_TEXT_DARK,
                size_hint_y=None,
                height=dp(82),
                font_size="13sp",
                halign="center",
                valign="middle"
            )
            btn.bind(size=lambda instance, val: setattr(instance, "text_size", (val[0] - dp(8), None)))
            btn.bind(on_release=lambda x, sid=slot_id: self.open_omshanik_popup(sid))
            grid.add_widget(btn)

        scroll.add_widget(grid)
        self.content.add_widget(scroll)

    def open_omshanik_popup(self, slot_id):
        slot = self.db.get_omshanik_slot(slot_id)
        _, hive_num, frames, _ = slot

        box = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(10))
        box.add_widget(Label(text="Номер улья:", color=C_TEXT_LIGHT, size_hint_y=None, height=dp(24)))
        inp_h = TextInput(text=hive_num, multiline=False, font_size="16sp", size_hint_y=None, height=dp(42))
        box.add_widget(inp_h)

        box.add_widget(Label(text="Количество рамок в зиму:", color=C_TEXT_LIGHT, size_hint_y=None, height=dp(24)))
        inp_f = TextInput(text=str(frames) if frames else "", input_filter="int", multiline=False, font_size="16sp", size_hint_y=None, height=dp(42))
        box.add_widget(inp_f)

        btns = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        btn_ok = FlatButton(text="Сохранить", bg_color=C_BTN_SUCCESS)
        btn_del = FlatButton(text="Убрать", bg_color=C_BTN_DANGER)
        btns.add_widget(btn_ok)
        btns.add_widget(btn_del)
        box.add_widget(btns)

        popup = Popup(title=f"Омшаник — Место #{slot_id}", content=box, size_hint=(0.88, 0.48))

        def save_slot(instance):
            f_val = int(inp_f.text) if inp_f.text.strip().isdigit() else 0
            if inp_h.text.strip():
                self.db.save_omshanik_slot(slot_id, inp_h.text, f_val)
            else:
                self.db.clear_omshanik_slot(slot_id)
            popup.dismiss()
            self.switch_tab("omsh")

        def clear_slot(instance):
            self.db.clear_omshanik_slot(slot_id)
            popup.dismiss()
            self.switch_tab("omsh")

        btn_ok.bind(on_release=save_slot)
        btn_del.bind(on_release=clear_slot)
        popup.open()

    def make_backup(self, instance):
        try:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            b_path = os.path.join(self.user_data_dir, f"paseka100_backup_{ts}.db")
            shutil.copy2(self.db_path, b_path)
            self.show_msg("Резервная копия", f"Копия базы создана:\n{b_path}")
        except Exception as e:
            self.show_msg("Ошибка", str(e))

    def show_msg(self, title, text):
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(10))
        lbl = Label(text=text, color=C_TEXT_LIGHT, font_size="15sp")
        lbl.bind(size=lambda instance, val: setattr(instance, "text_size", (val[0] - dp(10), None)))
        btn = FlatButton(text="OK", bg_color=C_BTN_PRIMARY, size_hint_y=None, height=dp(42))
        box.add_widget(lbl)
        box.add_widget(btn)
        popup = Popup(title=title, content=box, size_hint=(0.85, 0.42))
        btn.bind(on_release=popup.dismiss)
        popup.open()

if __name__ == "__main__":
    PasekaApp().run()
