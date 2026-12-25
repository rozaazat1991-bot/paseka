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

class PasekaApp(App):
    def build(self):
        self.title = "Paseka 100"
        self.current_tab = "overview"
        self.selected_slot = 1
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
                status TEXT,
                comment TEXT DEFAULT ''
            )
            """
        )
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
            c.execute("INSERT OR IGNORE INTO hives (slot, hive_num, queen_year, status, comment) VALUES (?, '', '', 'Свободно', '')", (i,))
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
        self.current_tab = tab_name
        self.update_tab_styles()
        self.content_area.clear_widgets()
        if tab_name == "overview":
            self.build_overview_tab()
        elif tab_name == "hive":
            self.build_hive_tab()
        elif tab_name == "winter":
            self.build_winter_tab()

    # --- ВКЛАДКА ОБЗОР (100) ---
    def build_overview_tab(self):
        conn = self.get_conn()
        rows = conn.execute("SELECT slot, hive_num, queen_year, status FROM hives ORDER BY slot ASC").fetchall()
        conn.close()

        occupied = sum(1 for r in rows if r[1].strip() != "")
        counter_lbl = Label(
            text=f"Занято: {occupied} из 100",
            size_hint_y=None,
            height=dp(36),
            color=(0.1, 0.12, 0.15, 1),
            bold=True,
            font_size=sp(16),
        )
        with counter_lbl.canvas.before:
            Color(0.87, 0.89, 0.91, 1)
            rect = Rectangle(pos=counter_lbl.pos, size=counter_lbl.size)
        counter_lbl.bind(pos=lambda inst, val: setattr(rect, "pos", val), size=lambda inst, val: setattr(rect, "size", val))
        self.content_area.add_widget(counter_lbl)

        scroll = ScrollView()
        grid = GridLayout(cols=3, spacing=dp(6), size_hint_y=None, row_default_height=dp(96), row_force_default=True)
        grid.bind(minimum_height=grid.setter("height"))

        for slot, h_num, q_year, status in rows:
            if h_num.strip() == "":
                txt = f"Место #{slot}\n— свободно —"
                bg = STATUS_COLORS["Свободно"]
            else:
                yr_part = f" ({q_year})" if q_year.strip() else ""
                txt = f"Место #{slot}\nУлей №{h_num}{yr_part}\n{status}"
                bg = STATUS_COLORS.get(status, STATUS_COLORS["Норма"])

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
            btn.bind(on_release=lambda inst, s=slot: self.open_slot_for_edit(s))
            grid.add_widget(btn)

        scroll.add_widget(grid)
        self.content_area.add_widget(scroll)

    def open_slot_for_edit(self, slot):
        self.selected_slot = slot
        self.switch_tab("hive")

    # --- ВКЛАДКА УЛЕЙ ---
    def build_hive_tab(self):
        conn = self.get_conn()
        h_num, q_year, status, comment = conn.execute(
            "SELECT hive_num, queen_year, status, comment FROM hives WHERE slot=?", (self.selected_slot,)
        ).fetchone()
        conn.close()

        scroll = ScrollView()
        form = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(6), size_hint_y=None)
        form.bind(minimum_height=form.setter("height"))

        form.add_widget(Label(
            text=f"Карточка: Место #{self.selected_slot}",
            size_hint_y=None,
            height=dp(36),
            color=(0.12, 0.22, 0.35, 1),
            bold=True,
            font_size=sp(18),
        ))

        form.add_widget(self._field_label("Номер улья:"))
        self.inp_hive_num = TextInput(text=h_num, multiline=False, size_hint_y=None, height=dp(44), font_size=sp(16))
        form.add_widget(self.inp_hive_num)

        form.add_widget(self._field_label("Год матки (например, 2026):"))
        self.inp_queen_year = TextInput(text=q_year, multiline=False, size_hint_y=None, height=dp(44), font_size=sp(16))
        form.add_widget(self.inp_queen_year)

        form.add_widget(self._field_label("Состояние / статус семьи:"))
        self.spn_status = Spinner(
            text=status if status in STATUS_LIST else "Норма",
            values=STATUS_LIST,
            size_hint_y=None,
            height=dp(46),
            font_size=sp(16),
            background_normal="",
            background_color=(0.24, 0.45, 0.65, 1),
        )
        form.add_widget(self.spn_status)

        form.add_widget(self._field_label("Заметка по осмотру улья:"))
        self.inp_comment = TextInput(text=comment, multiline=True, size_hint_y=None, height=dp(100), font_size=sp(15))
        form.add_widget(self.inp_comment)

        btn_row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        save_btn = Button(text="Сохранить", background_normal="", background_color=(0.20, 0.60, 0.36, 1), bold=True, font_size=sp(16))
        clear_btn = Button(text="Освободить место", background_normal="", background_color=(0.82, 0.30, 0.30, 1), bold=True, font_size=sp(15))
        save_btn.bind(on_release=self.save_hive_card)
        clear_btn.bind(on_release=self.clear_hive_card)
        btn_row.add_widget(save_btn)
        btn_row.add_widget(clear_btn)
        form.add_widget(btn_row)

        scroll.add_widget(form)
        self.content_area.add_widget(scroll)

    def _field_label(self, text):
        return Label(text=text, size_hint_y=None, height=dp(26), color=(0.15, 0.18, 0.22, 1), bold=True, font_size=sp(14))

    def save_hive_card(self, *_):
        h_num = self.inp_hive_num.text.strip()
        q_year = self.inp_queen_year.text.strip()
        status = "Свободно" if h_num == "" else self.spn_status.text
        comment = self.inp_comment.text.strip()
        conn = self.get_conn()
        conn.execute("UPDATE hives SET hive_num=?, queen_year=?, status=?, comment=? WHERE slot=?", (h_num, q_year, status, comment, self.selected_slot))
        conn.commit()
        conn.close()
        self.switch_tab("overview")

    def clear_hive_card(self, *_):
        conn = self.get_conn()
        conn.execute("UPDATE hives SET hive_num='', queen_year='', status='Свободно', comment='' WHERE slot=?", (self.selected_slot,))
        conn.commit()
        conn.close()
        self.switch_tab("overview")
            # --- ВКЛАДКА ОМШАНИК (КАК НА ФОТО: ТЕМПЕРАТУРА + ИСТОРИЯ + СЕТКА 100 МЕСТ) ---
    def build_winter_tab(self):
        conn = self.get_conn()
        w_rows = conn.execute("SELECT w_slot, hive_num, frames FROM winter_slots ORDER BY w_slot ASC").fetchall()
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
        btn_rec_t = Button(
            text="Записать °C",
            size_hint_x=0.32,
            background_normal="",
            background_color=(0.24, 0.45, 0.65, 1),
            color=(1, 1, 1, 1),
            bold=True,
            font_size=sp(15),
        )
        btn_hist_t = Button(
            text="История",
            size_hint_x=0.26,
            background_normal="",
            background_color=(0.35, 0.42, 0.48, 1),
            color=(1, 1, 1, 1),
            bold=True,
            font_size=sp(15),
        )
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
            if h_num.strip() == "":
                txt = f"Место #{w_slot}\n— пусто —"
                bg = (0.87, 0.89, 0.91, 1)
            else:
                txt = f"Место #{w_slot}\nУлей №{h_num}\nРамок: {frames}"
                bg = (0.76, 0.87, 0.96, 1)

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
        stamp = datetime.now().strftime("%d.%m %H:%M")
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
        active_hives = [r[0] for r in conn.execute("SELECT hive_num FROM hives WHERE hive_num!='' ORDER BY slot ASC").fetchall()]
        conn.close()

        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        box.add_widget(Label(text="Номер улья (или выберите из списка):", size_hint_y=None, height=dp(26), font_size=sp(14.5), bold=True))

        inp_h = TextInput(text=cur_hive, hint_text="Например: 41", multiline=False, size_hint_y=None, height=dp(44), font_size=sp(16))
        box.add_widget(inp_h)

        if active_hives:
            spn = Spinner(
                text="Выбрать улей с пасеки",
                values=active_hives,
                size_hint_y=None,
                height=dp(42),
                background_normal="",
                background_color=(0.24, 0.45, 0.65, 1),
            )
            spn.bind(text=lambda inst, val: setattr(inp_h, "text", val))
            box.add_widget(spn)

        box.add_widget(Label(text="Количество рамок в зиму:", size_hint_y=None, height=dp(26), font_size=sp(14.5), bold=True))
        inp_f = TextInput(text=str(cur_frames) if cur_frames else "8", multiline=False, input_filter="int", size_hint_y=None, height=dp(44), font_size=sp(16))
        box.add_widget(inp_f)

        btns = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
        b_save = Button(text="Поставить", background_normal="", background_color=(0.20, 0.60, 0.36, 1), bold=True, font_size=sp(16))
        b_free = Button(text="Убрать (пусто)", background_normal="", background_color=(0.82, 0.30, 0.30, 1), bold=True, font_size=sp(15))
        btns.add_widget(b_save)
        btns.add_widget(b_free)
        box.add_widget(btns)

        pop = Popup(title=f"Омшаник: Место #{w_slot}", content=box, size_hint=(0.9, 0.62))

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

    # --- ОКНО ЗАМЕТОК ПАСЕЧНИКА (ПО НАЖАТИЮ НА ШАПКУ) ---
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

    # --- ЭКСПОРТ РЕЗЕРВНОЙ КОПИИ ---
    def export_backup(self, *_):
        try:
            target_dir = "/storage/emulated/0/Download"
            if not os.path.exists(target_dir):
                target_dir = os.path.expanduser("~")
            stamp = datetime.now().strftime("%Y%m%d_%H%M")
            csv_path = os.path.join(target_dir, f"paseka_backup_{stamp}.csv")

            conn = self.get_conn()
            hives = conn.execute("SELECT slot, hive_num, queen_year, status, comment FROM hives WHERE hive_num!='' ORDER BY slot ASC").fetchall()
            winters = conn.execute("SELECT w_slot, hive_num, frames FROM winter_slots WHERE hive_num!='' ORDER BY w_slot ASC").fetchall()
            notes = conn.execute("SELECT note_date, note_text FROM notes ORDER BY id DESC").fetchall()
            conn.close()

            with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f, delimiter=";")
                writer.writerow(["Место", "Номер улья", "Год матки", "Статус", "Заметка"])
                for r in hives:
                    writer.writerow([r[0], r[1], r[2], r[3], r[4]])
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
    
