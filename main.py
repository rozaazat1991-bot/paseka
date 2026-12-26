import os
import csv
import sqlite3
from datetime import datetime
from kivy.app import App
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput

Window.clearcolor = (0.94, 0.95, 0.96, 1)

STATUS_COLORS = {
    "Норма": (0.76, 0.91, 0.78, 1),
    "Медовик": (0.72, 0.87, 0.97, 1),
    "Требует осмотра": (0.99, 0.85, 0.42, 1),
    "Аскосфероз": (0.95, 0.47, 0.47, 1),
    "Безматочная": (0.95, 0.47, 0.47, 1),
    "Слабая": (0.99, 0.85, 0.42, 1),
    "Свободно": (0.87, 0.89, 0.91, 1),
}

STATUS_LIST = [
    "Норма",
    "Медовик",
    "Требует осмотра",
    "Аскосфероз",
    "Безматочная",
    "Слабая",
]

MARK_COLORS_LIST = [
    "Без метки",
    "Белая (1, 6)",
    "Жёлтая (2, 7)",
    "Красная (3, 8)",
    "Зелёная (4, 9)",
    "Синяя (5, 0)",
]

class PasekaApp(App):
    def build(self):
        self.title = "Paseka 100"
        self.current_tab = "overview"
        self.selected_slot = 1
        self.select_mode = False
        self.marked_slots = set()
        self.db_path = os.path.join(self.user_data_dir, "paseka_100.db")
        self.init_db()

        root = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(8))

        header_btn = Button(
            text="ЖУРНАЛ ПАСЕКИ (100)",
            size_hint_y=None,
            height=dp(52),
            background_normal="",
            background_color=(0.18, 0.34, 0.49, 1),
            color=(1, 1, 1, 1),
            bold=True,
            font_size=sp(19),
        )
        header_btn.bind(on_release=self.open_notes_popup)
        root.add_widget(header_btn)

        tabs_box = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
        self.btn_tab_overview = Button(text="Обзор (100)", background_normal="", bold=True, font_size=sp(16))
        self.btn_tab_hive = Button(text="Улей", background_normal="", bold=True, font_size=sp(16))
        self.btn_tab_winter = Button(text="Омшаник", background_normal="", bold=True, font_size=sp(16))

        self.btn_tab_overview.bind(on_release=lambda *_: self.switch_tab("overview"))
        self.btn_tab_hive.bind(on_release=lambda *_: self.switch_tab("hive"))
        self.btn_tab_winter.bind(on_release=lambda *_: self.switch_tab("winter"))

        tabs_box.add_widget(self.btn_tab_overview)
        tabs_box.add_widget(self.btn_tab_hive)
        tabs_box.add_widget(self.btn_tab_winter)
        root.add_widget(tabs_box)

        self.content_area = BoxLayout(orientation="vertical", spacing=dp(6))
        root.add_widget(self.content_area)

        backup_btn = Button(
            text="Резервная копия базы",
            size_hint_y=None,
            height=dp(48),
            background_normal="",
            background_color=(0.35, 0.42, 0.48, 1),
            color=(1, 1, 1, 1),
            bold=True,
            font_size=sp(16),
        )
        backup_btn.bind(on_release=self.export_backup)
        root.add_widget(backup_btn)

        self.switch_tab("overview")
        return root

    def get_conn(self):
        return sqlite3.connect(self.db_path)

    def init_db(self):
        conn = self.get_conn()
        c = conn.cursor()
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS hives (
                slot INTEGER PRIMARY KEY,
                hive_num TEXT,
                queen_year TEXT,
                mark_color TEXT DEFAULT 'Без метки',
                status TEXT,
                comment TEXT DEFAULT ''
            )
            """
        )
        cols = [r[1] for r in c.execute("PRAGMA table_info(hives)").fetchall()]
        if "mark_color" not in cols:
            c.execute("ALTER TABLE hives ADD COLUMN mark_color TEXT DEFAULT 'Без метки'")

        c.execute(
            """
            CREATE TABLE IF NOT EXISTS winter_slots (
                w_slot INTEGER PRIMARY KEY,
                hive_num TEXT DEFAULT '',
                frames INTEGER DEFAULT 0
            )
            """
        )
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS winter_temp (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                temp_val TEXT NOT NULL,
                recorded_at TEXT NOT NULL
            )
            """
        )
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                note_date TEXT NOT NULL,
                note_text TEXT NOT NULL
            )
            """
        )
        for i in range(1, 101):
            c.execute(
                "INSERT OR IGNORE INTO hives (slot, hive_num, queen_year, mark_color, status, comment) VALUES (?, '', '', 'Без метки', 'Свободно', '')",
                (i,),
            )
            c.execute("INSERT OR IGNORE INTO winter_slots (w_slot, hive_num, frames) VALUES (?, '', 0)", (i,))
        conn.commit()
        conn.close()

    def update_tab_styles(self):
        active_col = (0.20, 0.60, 0.36, 1)
        inactive_col = (0.35, 0.42, 0.48, 1)
        self.btn_tab_overview.background_color = active_col if self.current_tab == "overview" else inactive_col
        self.btn_tab_hive.background_color = active_col if self.current_tab == "hive" else inactive_col
        self.btn_tab_winter.background_color = active_col if self.current_tab == "winter" else inactive_col

    def switch_tab(self, tab_name):
        if tab_name != "overview":
            self.select_mode = False
            self.marked_slots.clear()
        self.current_tab = tab_name
        self.update_tab_styles()
        self.content_area.clear_widgets()
        if tab_name == "overview":
            self.build_overview_tab()
        elif tab_name == "hive":
            self.build_hive_tab()
        elif tab_name == "winter":
            self.build_winter_tab()
                def build_overview_tab(self):
        conn = self.get_conn()
        rows = conn.execute("SELECT slot, hive_num, queen_year, status FROM hives ORDER BY slot ASC").fetchall()
        winter_hives = {r[0].strip() for r in conn.execute("SELECT hive_num FROM winter_slots WHERE hive_num!=''").fetchall()}
        conn.close()

        occupied = sum(1 for r in rows if r[1].strip() != "")

        top_bar = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        counter_lbl = Label(
            text=f"Занято: {occupied} из 100",
            size_hint_x=0.52,
            color=(0.1, 0.12, 0.15, 1),
            bold=True,
            font_size=sp(15.5),
        )
        with counter_lbl.canvas.before:
            Color(0.87, 0.89, 0.91, 1)
            rect = Rectangle(pos=counter_lbl.pos, size=counter_lbl.size)
        counter_lbl.bind(pos=lambda inst, val: setattr(rect, "pos", val), size=lambda inst, val: setattr(rect, "size", val))

        sel_toggle_btn = Button(
            text="Отмена выбора" if self.select_mode else "В омшаник",
            size_hint_x=0.48,
            background_normal="",
            background_color=(0.82, 0.30, 0.30, 1) if self.select_mode else (0.24, 0.45, 0.65, 1),
            color=(1, 1, 1, 1),
            bold=True,
            font_size=sp(14.5),
        )
        sel_toggle_btn.bind(on_release=self.toggle_select_mode)

        top_bar.add_widget(counter_lbl)
        top_bar.add_widget(sel_toggle_btn)
        self.content_area.add_widget(top_bar)

        if self.select_mode:
            copy_btn = Button(
                text=f"Занести в омшаник ({len(self.marked_slots)})",
                size_hint_y=None,
                height=dp(44),
                background_normal="",
                background_color=(0.20, 0.60, 0.36, 1) if self.marked_slots else (0.55, 0.60, 0.65, 1),
                color=(1, 1, 1, 1),
                bold=True,
                font_size=sp(15.5),
            )
            copy_btn.bind(on_release=self.copy_marked_to_winter)
            self.content_area.add_widget(copy_btn)

        scroll = ScrollView()
        grid = GridLayout(cols=3, spacing=dp(6), size_hint_y=None, row_default_height=dp(102), row_force_default=True)
        grid.bind(minimum_height=grid.setter("height"))

        for slot, h_num, q_year, status in rows:
            is_free = h_num.strip() == ""
            is_marked = slot in self.marked_slots
            in_w = h_num.strip() in winter_hives
            if is_free:
                txt = f"Место #{slot}\n— свободно —"
                bg = STATUS_COLORS["Свободно"]
            else:
                yr_part = f" ({q_year})" if q_year.strip() else ""
                mark_prefix = "[✓] " if is_marked else ""
                w_tag = "\n[В омшанике]" if in_w else ""
                txt = f"{mark_prefix}Место #{slot}\nУлей №{h_num}{yr_part}\n{status}{w_tag}"
                bg = (0.45, 0.72, 0.96, 1) if is_marked else STATUS_COLORS.get(status, STATUS_COLORS["Норма"])

            btn = Button(
                text=txt,
                background_normal="",
                background_color=bg,
                color=(0.08, 0.1, 0.12, 1),
                bold=True,
                font_size=sp(13),
                halign="center",
                valign="middle",
            )
            btn.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0] - dp(8), None)))
            btn.bind(on_release=lambda inst, s=slot, free=is_free: self.on_overview_card_tap(s, free))
            grid.add_widget(btn)

        scroll.add_widget(grid)
        self.content_area.add_widget(scroll)

    def toggle_select_mode(self, *_):
        self.select_mode = not self.select_mode
        self.marked_slots.clear()
        self.switch_tab("overview")

    def on_overview_card_tap(self, slot, is_free):
        if not self.select_mode:
            self.selected_slot = slot
            self.switch_tab("hive")
            return
        if is_free:
            return
        if slot in self.marked_slots:
            self.marked_slots.remove(slot)
        else:
            self.marked_slots.add(slot)
        self.switch_tab("overview")

    def copy_marked_to_winter(self, *_):
        if not self.marked_slots:
            return
        conn = self.get_conn()
        chosen_hives = []
        for s in sorted(self.marked_slots):
            row = conn.execute("SELECT hive_num FROM hives WHERE slot=?", (s,)).fetchone()
            if row and row[0].strip():
                chosen_hives.append(row[0].strip())

        existing_winter = {
            r[0].strip()
            for r in conn.execute("SELECT hive_num FROM winter_slots WHERE hive_num!=''").fetchall()
        }
        free_w_slots = [
            r[0]
            for r in conn.execute("SELECT w_slot FROM winter_slots WHERE hive_num='' ORDER BY w_slot ASC").fetchall()
        ]

        added = 0
        for hn in chosen_hives:
            if hn in existing_winter:
                continue
            if not free_w_slots:
                break
            ws = free_w_slots.pop(0)
            conn.execute("UPDATE winter_slots SET hive_num=?, frames=8 WHERE w_slot=?", (hn, ws))
            existing_winter.add(hn)
            added += 1

        conn.commit()
        conn.close()
        self.select_mode = False
        self.marked_slots.clear()
        self.switch_tab("winter")

        pop = Popup(
            title="Перенос в омшаник",
            content=Label(text=f"Занесено семей в омшаник: {added}\n(по умолчанию указано 8 рамок)", halign="center"),
            size_hint=(0.86, 0.32),
        )
        pop.open()

    def build_hive_tab(self):
        conn = self.get_conn()
        h_num, q_year, m_col, status, comment = conn.execute(
            "SELECT hive_num, queen_year, mark_color, status, comment FROM hives WHERE slot=?",
            (self.selected_slot,),
        ).fetchone()
        conn.close()

        scroll = ScrollView()
        form = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(6), size_hint_y=None)
        form.bind(minimum_height=form.setter("height"))

        nav_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        btn_prev = Button(text="< Пред.", size_hint_x=0.30, background_normal="", background_color=(0.35, 0.42, 0.48, 1), color=(1, 1, 1, 1), bold=True, font_size=sp(15.5))
        lbl_slot = Label(text=f"Место #{self.selected_slot}", size_hint_x=0.40, color=(0.12, 0.22, 0.35, 1), bold=True, font_size=sp(18))
        btn_next = Button(text="След. >", size_hint_x=0.30, background_normal="", background_color=(0.35, 0.42, 0.48, 1), color=(1, 1, 1, 1), bold=True, font_size=sp(15.5))
        btn_prev.bind(on_release=lambda *_: self.step_hive_slot(-1))
        btn_next.bind(on_release=lambda *_: self.step_hive_slot(1))
        nav_row.add_widget(btn_prev)
        nav_row.add_widget(lbl_slot)
        nav_row.add_widget(btn_next)
        form.add_widget(nav_row)

        form.add_widget(self._field_label("Номер улья:"))
        self.inp_hive_num = TextInput(text=h_num, multiline=False, size_hint_y=None, height=dp(44), font_size=sp(16))
        form.add_widget(self.inp_hive_num)

        form.add_widget(self._field_label("Год матки:"))
        self.inp_queen_year = TextInput(text=q_year, multiline=False, size_hint_y=None, height=dp(44), font_size=sp(16))
        form.add_widget(self.inp_queen_year)

        form.add_widget(self._field_label("Цвет метки:"))
        self.spn_mark = Spinner(
            text=m_col if m_col in MARK_COLORS_LIST else "Без метки",
            values=MARK_COLORS_LIST,
            size_hint_y=None,
            height=dp(46),
            font_size=sp(16),
            background_normal="",
            background_color=(0.35, 0.42, 0.48, 1),
        )
        form.add_widget(self.spn_mark)

        form.add_widget(self._field_label("Статус семьи:"))
        self.spn_status = Spinner(
            text=status if status in STATUS_LIST else "Норма",
            values=STATUS_LIST,
            size_hint_y=None,
            height=dp(46),
            font_size=sp(16),
            background_normal="",
            background_color=(0.35, 0.42, 0.48, 1),
        )
        form.add_widget(self.spn_status)

        form.add_widget(self._field_label("Заметки:"))
        self.inp_comment = TextInput(text=comment, multiline=True, size_hint_y=None, height=dp(95), font_size=sp(15))
        form.add_widget(self.inp_comment)

        btn_row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        save_btn = Button(text="Сохранить", background_normal="", background_color=(0.20, 0.60, 0.36, 1), bold=True, font_size=sp(16))
        clear_btn = Button(text="Очистить", background_normal="", background_color=(0.82, 0.30, 0.30, 1), bold=True, font_size=sp(16))
        save_btn.bind(on_release=self.save_hive_card)
        clear_btn.bind(on_release=self.clear_hive_card)
        btn_row.add_widget(save_btn)
        btn_row.add_widget(clear_btn)
        form.add_widget(btn_row)

        scroll.add_widget(form)
        self.content_area.add_widget(scroll)

    def _field_label(self, text):
        return Label(text=text, size_hint_y=None, height=dp(26), color=(0.15, 0.18, 0.22, 1), bold=True, font_size=sp(14))

    def _write_current_hive_to_db(self):
        h_num = self.inp_hive_num.text.strip()
        q_year = self.inp_queen_year.text.strip()
        m_col = self.spn_mark.text
        status = "Свободно" if h_num == "" else self.spn_status.text
        comment = self.inp_comment.text.strip()
        conn = self.get_conn()
        conn.execute(
            "UPDATE hives SET hive_num=?, queen_year=?, mark_color=?, status=?, comment=? WHERE slot=?",
            (h_num, q_year, m_col, status, comment, self.selected_slot),
        )
        conn.commit()
        conn.close()

    def step_hive_slot(self, delta):
        self._write_current_hive_to_db()
        nxt = self.selected_slot + delta
        if nxt < 1:
            nxt = 100
        elif nxt > 100:
            nxt = 1
        self.selected_slot = nxt
        self.switch_tab("hive")

    def save_hive_card(self, *_):
        self._write_current_hive_to_db()
        self.switch_tab("overview")

    def clear_hive_card(self, *_):
        conn = self.get_conn()
        conn.execute(
            "UPDATE hives SET hive_num='', queen_year='', mark_color='Без метки', status='Свободно', comment='' WHERE slot=?",
            (self.selected_slot,),
        )
        conn.commit()
        conn.close()
        self.switch_tab("overview")
            def build_winter_tab(self):
        conn = self.get_conn()
        w_rows = conn.execute("SELECT w_slot, hive_num, frames FROM winter_slots ORDER BY w_slot ASC").fetchall()
        status_map = {
            r[0].strip(): r[1]
            for r in conn.execute("SELECT hive_num, status FROM hives WHERE hive_num!=''").fetchall()
        }
        last_t = conn.execute("SELECT temp_val, recorded_at FROM winter_temp ORDER BY id DESC LIMIT 1").fetchone()
        conn.close()

        fam_count = sum(1 for r in w_rows if r[1].strip() != "")
        frames_sum = sum(int(r[2]) for r in w_rows if r[1].strip() != "")

        summary_lbl = Label(
            text=f"Зимует семей: {fam_count} | Рамок: {frames_sum}",
            size_hint_y=None,
            height=dp(36),
            color=(0.08, 0.14, 0.22, 1),
            bold=True,
            font_size=sp(16),
        )
        with summary_lbl.canvas.before:
            Color(0.84, 0.90, 0.96, 1)
            s_rect = Rectangle(pos=summary_lbl.pos, size=summary_lbl.size)
        summary_lbl.bind(pos=lambda inst, val: setattr(s_rect, "pos", val), size=lambda inst, val: setattr(s_rect, "size", val))
        self.content_area.add_widget(summary_lbl)

        temp_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        self.inp_temp = TextInput(hint_text="Темп. °C", multiline=False, font_size=sp(16), size_hint_x=0.42)
        btn_rec_t = Button(text="Записать °C", size_hint_x=0.32, background_normal="", background_color=(0.24, 0.45, 0.65, 1), color=(1, 1, 1, 1), bold=True, font_size=sp(15))
        btn_hist_t = Button(text="История", size_hint_x=0.26, background_normal="", background_color=(0.35, 0.42, 0.48, 1), color=(1, 1, 1, 1), bold=True, font_size=sp(15))
        btn_rec_t.bind(on_release=self.record_winter_temp)
        btn_hist_t.bind(on_release=self.open_temp_history)
        temp_row.add_widget(self.inp_temp)
        temp_row.add_widget(btn_rec_t)
        temp_row.add_widget(btn_hist_t)
        self.content_area.add_widget(temp_row)

        last_txt = f"Посл: {last_t[0]} °C ({last_t[1]})" if last_t else "Посл: замеров температуры пока нет"
        last_lbl = Label(text=last_txt, size_hint_y=None, height=dp(26), color=(0.12, 0.14, 0.18, 1), bold=True, font_size=sp(14.5))
        self.content_area.add_widget(last_lbl)

        scroll = ScrollView()
        grid = GridLayout(cols=3, spacing=dp(6), size_hint_y=None, row_default_height=dp(96), row_force_default=True)
        grid.bind(minimum_height=grid.setter("height"))

        for w_slot, h_num, frames in w_rows:
            hn_clean = h_num.strip()
            if hn_clean == "":
                txt = f"Место #{w_slot}\n— пусто —"
                bg = STATUS_COLORS["Свободно"]
            else:
                st = status_map.get(hn_clean, "Норма")
                txt = f"Место #{w_slot}\nУлей №{hn_clean}\nРамок: {frames}"
                bg = STATUS_COLORS.get(st, STATUS_COLORS["Норма"])

            btn = Button(
                text=txt,
                background_normal="",
                background_color=bg,
                color=(0.08, 0.1, 0.12, 1),
                bold=True,
                font_size=sp(13.5),
                halign="center",
                valign="middle",
            )
            btn.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0] - dp(8), None)))
            btn.bind(on_release=lambda inst, ws=w_slot: self.open_winter_slot_popup(ws))
            grid.add_widget(btn)

        scroll.add_widget(grid)
        self.content_area.add_widget(scroll)

    def record_winter_temp(self, *_):
        val = self.inp_temp.text.strip()
        if not val:
            return
        stamp = datetime.now().strftime("%d.%m.%Y")
        conn = self.get_conn()
        conn.execute("INSERT INTO winter_temp (temp_val, recorded_at) VALUES (?, ?)", (val, stamp))
        conn.commit()
        conn.close()
        self.switch_tab("winter")

    def open_temp_history(self, *_):
        conn = self.get_conn()
        rows = conn.execute("SELECT id, temp_val, recorded_at FROM winter_temp ORDER BY id DESC").fetchall()
        conn.close()

        box = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(8))
        scroll = ScrollView()
        lst = BoxLayout(orientation="vertical", spacing=dp(6), size_hint_y=None)
        lst.bind(minimum_height=lst.setter("height"))

        if not rows:
            lst.add_widget(Label(text="История замеров пуста", size_hint_y=None, height=dp(50), font_size=sp(15)))
        else:
            for tid, tval, ttime in rows:
                row_b = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
                lbl = Label(text=f"{ttime}  —  {tval} °C", font_size=sp(16), bold=True, halign="left")
                lbl.bind(size=lambda inst, val: setattr(inst, "text_size", val))
                del_b = Button(text="✕", size_hint_x=None, width=dp(40), background_normal="", background_color=(0.85, 0.32, 0.32, 1))
                row_b.add_widget(lbl)
                row_b.add_widget(del_b)
                lst.add_widget(row_b)

                def _del(inst, i=tid, rb=row_b):
                    c = self.get_conn()
                    c.execute("DELETE FROM winter_temp WHERE id=?", (i,))
                    c.commit()
                    c.close()
                    lst.remove_widget(rb)
                    self.switch_tab("winter")

                del_b.bind(on_release=_del)

        scroll.add_widget(lst)
        box.add_widget(scroll)
        close_b = Button(text="Закрыть", size_hint_y=None, height=dp(44), background_normal="", background_color=(0.35, 0.42, 0.48, 1), bold=True)
        box.add_widget(close_b)

        pop = Popup(title="История температуры в омшанике", content=box, size_hint=(0.9, 0.8))
        close_b.bind(on_release=pop.dismiss)
        pop.open()

    def open_winter_slot_popup(self, w_slot):
        conn = self.get_conn()
        cur_hive, cur_frames = conn.execute("SELECT hive_num, frames FROM winter_slots WHERE w_slot=?", (w_slot,)).fetchone()
        conn.close()

        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        box.add_widget(Label(text="Номер улья (или занесите из «Обзора»):", size_hint_y=None, height=dp(26), font_size=sp(14.5), bold=True))

        inp_h = TextInput(text=cur_hive, hint_text="Например: 41", multiline=False, size_hint_y=None, height=dp(44), font_size=sp(16))
        box.add_widget(inp_h)

        box.add_widget(Label(text="Количество рамок в улье на зимовку:", size_hint_y=None, height=dp(26), font_size=sp(14.5), bold=True))

        frames_row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
        inp_f = TextInput(text=str(cur_frames) if cur_frames else "8", multiline=False, input_filter="int", font_size=sp(18), halign="center")
        btn_minus = Button(text="-1", size_hint_x=None, width=dp(56), background_normal="", background_color=(0.35, 0.42, 0.48, 1), bold=True, font_size=sp(18))
        btn_plus = Button(text="+1", size_hint_x=None, width=dp(56), background_normal="", background_color=(0.35, 0.42, 0.48, 1), bold=True, font_size=sp(18))

        def _chg(delta):
            v = int(inp_f.text) if inp_f.text.isdigit() else 0
            inp_f.text = str(max(1, v + delta))

        btn_minus.bind(on_release=lambda *_: _chg(-1))
        btn_plus.bind(on_release=lambda *_: _chg(1))
        frames_row.add_widget(btn_minus)
        frames_row.add_widget(inp_f)
        frames_row.add_widget(btn_plus)
        box.add_widget(frames_row)

        btns = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
        b_save = Button(text="Сохранить", background_normal="", background_color=(0.20, 0.60, 0.36, 1), bold=True, font_size=sp(16))
        b_free = Button(text="Убрать (в обзор)", background_normal="", background_color=(0.82, 0.30, 0.30, 1), bold=True, font_size=sp(15))
        btns.add_widget(b_save)
        btns.add_widget(b_free)
        box.add_widget(btns)

        pop = Popup(title=f"Омшаник: Место #{w_slot}", content=box, size_hint=(0.9, 0.52))

        def _save(*_):
            hn = inp_h.text.strip()
            fr = int(inp_f.text.strip()) if inp_f.text.strip().isdigit() else 0
            c = self.get_conn()
            c.execute("UPDATE winter_slots SET hive_num=?, frames=? WHERE w_slot=?", (hn, fr if hn else 0, w_slot))
            c.commit()
            c.close()
            pop.dismiss()
            self.switch_tab("winter")

        def _free(*_):
            c = self.get_conn()
            c.execute("UPDATE winter_slots SET hive_num='', frames=0 WHERE w_slot=?", (w_slot,))
            c.commit()
            c.close()
            pop.dismiss()
            self.switch_tab("winter")

        b_save.bind(on_release=_save)
        b_free.bind(on_release=_free)
        pop.open()

    def open_notes_popup(self, *_):
        layout = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(8))

        today_str = datetime.now().strftime("%d.%m.%Y")
        layout.add_widget(Label(
            text=f"Сегодняшняя дата (автоматически): {today_str}",
            size_hint_y=None,
            height=dp(30),
            color=(0.95, 0.95, 0.95, 1),
            bold=True,
            font_size=sp(14.5),
        ))

        self.note_input = TextInput(
            hint_text="Введите текст заметки (погода, подкормка, облет, работы)...",
            multiline=True,
            size_hint_y=None,
            height=dp(90),
            font_size=sp(16),
        )
        layout.add_widget(self.note_input)

        add_btn = Button(
            text="Сохранить заметку",
            size_hint_y=None,
            height=dp(46),
            background_normal="",
            background_color=(0.20, 0.60, 0.36, 1),
            color=(1, 1, 1, 1),
            bold=True,
            font_size=sp(16),
        )
        layout.add_widget(add_btn)

        scroll = ScrollView()
        self.notes_list_box = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None, padding=(0, dp(4)))
        self.notes_list_box.bind(minimum_height=self.notes_list_box.setter("height"))
        scroll.add_widget(self.notes_list_box)
        layout.add_widget(scroll)

        close_btn = Button(
            text="Закрыть",
            size_hint_y=None,
            height=dp(44),
            background_normal="",
            background_color=(0.35, 0.42, 0.48, 1),
            color=(1, 1, 1, 1),
            bold=True,
            font_size=sp(16),
        )
        layout.add_widget(close_btn)

        popup = Popup(title="Заметки пасечника", title_size=sp(18), content=layout, size_hint=(0.95, 0.90))
        add_btn.bind(on_release=self.add_new_note)
        close_btn.bind(on_release=popup.dismiss)

        self.refresh_notes_list()
        popup.open()

    def add_new_note(self, *_):
        txt = self.note_input.text.strip()
        if not txt:
            return
        auto_date = datetime.now().strftime("%d.%m.%Y")
        conn = self.get_conn()
        conn.execute("INSERT INTO notes (note_date, note_text) VALUES (?, ?)", (auto_date, txt))
        conn.commit()
        conn.close()
        self.note_input.text = ""
        self.refresh_notes_list()

    def delete_note(self, note_id):
        conn = self.get_conn()
        conn.execute("DELETE FROM notes WHERE id=?", (note_id,))
        conn.commit()
        conn.close()
        self.refresh_notes_list()

    def refresh_notes_list(self):
        self.notes_list_box.clear_widgets()
        conn = self.get_conn()
        notes = conn.execute("SELECT id, note_date, note_text FROM notes ORDER BY id DESC").fetchall()
        conn.close()

        if not notes:
            self.notes_list_box.add_widget(
                Label(
                    text="Заметок пока нет.\nНапишите первую запись выше и нажмите «Сохранить заметку».",
                    size_hint_y=None,
                    height=dp(70),
                    color=(0.85, 0.85, 0.85, 1),
                    font_size=sp(15),
                    halign="center",
                )
            )
            return

        for nid, ndate, ntext in notes:
            card = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(4), size_hint_y=None)
            with card.canvas.before:
                Color(0.96, 0.97, 0.98, 1)
                bg_rect = Rectangle(pos=card.pos, size=card.size)
            card.bind(pos=lambda inst, val, r=bg_rect: setattr(r, "pos", val), size=lambda inst, val, r=bg_rect: setattr(r, "size", val))

            top_row = BoxLayout(size_hint_y=None, height=dp(32))
            date_lbl = Label(text=f"Дата: {ndate}", color=(0.12, 0.28, 0.48, 1), bold=True, font_size=sp(18.5), halign="left", valign="middle")
            date_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", val))

            del_btn = Button(text="✕", size_hint_x=None, width=dp(36), background_normal="", background_color=(0.85, 0.32, 0.32, 1), color=(1, 1, 1, 1), bold=True, font_size=sp(15))
            del_btn.bind(on_release=lambda inst, i=nid: self.delete_note(i))

            top_row.add_widget(date_lbl)
            top_row.add_widget(del_btn)

            body_lbl = Label(text=ntext, color=(0.1, 0.12, 0.14, 1), font_size=sp(15.5), halign="left", valign="top", size_hint_y=None)
            body_lbl.bind(
                width=lambda inst, val: setattr(inst, "text_size", (val, None)),
                texture_size=lambda inst, val: setattr(inst, "height", max(dp(28), val[1] + dp(6))),
            )

            card.add_widget(top_row)
            card.add_widget(body_lbl)
            card.height = dp(78)
            body_lbl.bind(height=lambda inst, val, c=card: setattr(c, "height", val + dp(46)))
            self.notes_list_box.add_widget(card)

    def export_backup(self, *_):
        try:
            target_dir = "/storage/emulated/0/Download"
            if not os.path.exists(target_dir):
                target_dir = os.path.expanduser("~")
            stamp = datetime.now().strftime("%Y%m%d_%H%M")
            csv_path = os.path.join(target_dir, f"paseka_backup_{stamp}.csv")

            conn = self.get_conn()
            hives = conn.execute(
                "SELECT slot, hive_num, queen_year, mark_color, status, comment FROM hives WHERE hive_num!='' ORDER BY slot ASC"
            ).fetchall()
            winters = conn.execute("SELECT w_slot, hive_num, frames FROM winter_slots WHERE hive_num!='' ORDER BY w_slot ASC").fetchall()
            notes = conn.execute("SELECT note_date, note_text FROM notes ORDER BY id DESC").fetchall()
            conn.close()

            with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f, delimiter=";")
                writer.writerow(["Место", "Номер улья", "Год матки", "Цвет метки", "Статус", "Заметка"])
                for r in hives:
                    writer.writerow([r[0], r[1], r[2], r[3], r[4], r[5]])
                writer.writerow([])
                writer.writerow(["Место в омшанике", "Номер улья", "Рамок"])
                for w in winters:
                    writer.writerow([w[0], w[1], w[2]])
                writer.writerow([])
                writer.writerow(["Дата заметки", "Текст заметки"])
                for n in notes:
                    writer.writerow([n[0], n[1]])

            msg = f"Резервная копия сохранена:\n{csv_path}"
        except Exception as e:
            msg = f"Ошибка сохранения: {e}"

        popup = Popup(title="Резервная копия", content=Label(text=msg, halign="center"), size_hint=(0.88, 0.35))
        popup.open()

if __name__ == "__main__":
    PasekaApp().run()
    
