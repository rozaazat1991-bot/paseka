import os, sqlite3, shutil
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
C_TAB_A = (0.20, 0.56, 0.34, 1)
C_TAB_I = (0.34, 0.44, 0.52, 1)
C_FREE = (0.83, 0.87, 0.90, 1)
C_USED = (0.72, 0.90, 0.76, 1)
C_OMSH = (0.74, 0.86, 0.95, 1)
C_PRI = (0.18, 0.52, 0.74, 1)
C_SUC = (0.20, 0.58, 0.35, 1)
C_DNG = (0.76, 0.26, 0.26, 1)
C_DARK = (0.10, 0.14, 0.18, 1)
C_WHT = (1, 1, 1, 1)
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
    "Норма", "Аскосфероз", "Безматочная", "Маточники / Роевое",
    "Лечение", "Требует осмотра", "Слабая семья", "Подкормка", "Медовик"
]

STATUS_COLORS = {
    "Аскосфероз": (0.96, 0.46, 0.46, 1),
    "Безматочная": (0.96, 0.46, 0.46, 1),
    "Маточники / Роевое": (0.96, 0.52, 0.46, 1),
    "Лечение": (0.96, 0.50, 0.50, 1),
    "Требует осмотра": (0.98, 0.86, 0.42, 1),
    "Слабая семья": (0.98, 0.84, 0.48, 1),
    "Подкормка": (0.98, 0.88, 0.52, 1),
    "Медовик": (0.56, 0.82, 0.98, 1),
}

class StyledBox(BoxLayout):
    def __init__(self, bg_color=C_BG, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(*bg_color)
            self._rect = Rectangle(size=self.size, pos=self.pos)
        self.bind(size=self._upd, pos=self._upd)
    def _upd(self, *a):
        self._rect.pos = self.pos
        self._rect.size = self.size

class FlatButton(Button):
    def __init__(self, bg_color=C_PRI, text_color=C_WHT, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = bg_color
        self.color = text_color
        self.bold = True

class PasekaDB:
    def __init__(self, path):
        self.path = path
        self.conn = sqlite3.connect(path)
        c = self.conn.cursor()
        c.execute("CREATE TABLE IF NOT EXISTS hives (cell_id INTEGER PRIMARY KEY, hive_num TEXT DEFAULT '', queen_year TEXT DEFAULT '', queen_color TEXT DEFAULT 'Без метки', status TEXT DEFAULT 'Норма', notes TEXT DEFAULT '', updated_at TEXT DEFAULT '')")
        c.execute("CREATE TABLE IF NOT EXISTS omsh (slot_id INTEGER PRIMARY KEY, hive_num TEXT DEFAULT '', frames INTEGER DEFAULT 0, updated_at TEXT DEFAULT '')")
        c.execute("CREATE TABLE IF NOT EXISTS temps (id INTEGER PRIMARY KEY AUTOINCREMENT, val TEXT, dt TEXT)")
        for i in range(1, TOTAL_CELLS + 1):
            c.execute("INSERT OR IGNORE INTO hives (cell_id) VALUES (?)", (i,))
            c.execute("INSERT OR IGNORE INTO omsh (slot_id) VALUES (?)", (i,))
        self.conn.commit()

class PasekaApp(App):
    def build(self):
        self.title = "Журнал пасеки (100)"
        os.makedirs(self.user_data_dir, exist_ok=True)
        self.db = PasekaDB(os.path.join(self.user_data_dir, "paseka100_ok.db"))
        self.sel = 1
        root = StyledBox(orientation="vertical", padding=dp(8), spacing=dp(6))
        hdr = StyledBox(bg_color=C_HEADER, size_hint_y=None, height=dp(46))
        hdr.add_widget(Label(text="ЖУРНАЛ ПАСЕКИ (100)", bold=True, font_size="18sp", color=C_WHT))
        root.add_widget(hdr)

        tabs = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        self.b_g = FlatButton(text="Обзор (100)", bg_color=C_TAB_A)
        self.b_h = FlatButton(text="Улей", bg_color=C_TAB_I)
        self.b_o = FlatButton(text="Омшаник", bg_color=C_TAB_I)
        self.b_g.bind(on_release=lambda x: self.go("g"))
        self.b_h.bind(on_release=lambda x: self.go("h"))
        self.b_o.bind(on_release=lambda x: self.go("o"))
        tabs.add_widget(self.b_g); tabs.add_widget(self.b_h); tabs.add_widget(self.b_o)
        root.add_widget(tabs)

        self.box = BoxLayout(orientation="vertical")
        root.add_widget(self.box)
        b_bk = FlatButton(text="Резервная копия базы", bg_color=C_TAB_I, size_hint_y=None, height=dp(40))
        b_bk.bind(on_release=self.backup)
        root.add_widget(b_bk)
        self.go("g")
        return root

    def go(self, t):
        self.b_g.background_color = C_TAB_A if t == "g" else C_TAB_I
        self.b_h.background_color = C_TAB_A if t == "h" else C_TAB_I
        self.b_o.background_color = C_TAB_A if t == "o" else C_TAB_I
        self.box.clear_widgets()
        if t == "g": self.view_grid()
        elif t == "h": self.view_hive(self.sel)
        else: self.view_omsh()

    def view_grid(self):
        rows = self.db.conn.cursor().execute("SELECT cell_id, hive_num, queen_year, queen_color, status FROM hives ORDER BY cell_id").fetchall()
        cnt = sum(1 for r in rows if r[1])
        bar = StyledBox(bg_color=(0.82, 0.88, 0.92, 1), size_hint_y=None, height=dp(34))
        bar.add_widget(Label(text=f"Занято: {cnt} из {TOTAL_CELLS}", color=C_DARK, bold=True))
        self.box.add_widget(bar)
        sc = ScrollView()
        gr = GridLayout(cols=3, spacing=dp(6), padding=[0, dp(6)], size_hint_y=None)
        gr.bind(minimum_height=gr.setter("height"))
        for cid, hnum, qyr, qcol, st in rows:
            if hnum:
                bg = STATUS_COLORS.get(st, QUEEN_COLORS.get(qcol, C_USED) if qcol != "Без метки" else C_USED)
                txt = f"Место #{cid}\nУлей №{hnum}{f' ({qyr})' if qyr else ''}\n{st or 'Норма'}"
            else:
                bg, txt = C_FREE, f"Место #{cid}\n— свободно —"
            b = FlatButton(text=txt, bg_color=bg, text_color=C_DARK, size_hint_y=None, height=dp(84), font_size="13sp", halign="center")
            b.bind(size=lambda i, v: setattr(i, "text_size", (v[0] - dp(8), None)))
            b.bind(on_release=lambda x, c=cid: (setattr(self, "sel", c), self.go("h")))
            gr.add_widget(b)
        sc.add_widget(gr); self.box.add_widget(sc)

    def view_hive(self, cid):
        _, hnum, qyr, qcol, st, notes, upd = self.db.conn.cursor().execute("SELECT * FROM hives WHERE cell_id=?", (cid,)).fetchone()
        sc = ScrollView()
        fm = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(4), size_hint_y=None)
        fm.bind(minimum_height=fm.setter("height"))
        nav = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        bp = FlatButton(text="< Пред.", bg_color=C_TAB_I, size_hint_x=0.3)
        bn = FlatButton(text="След. >", bg_color=C_TAB_I, size_hint_x=0.3)
        bp.bind(on_release=lambda x: (setattr(self, "sel", TOTAL_CELLS if cid == 1 else cid - 1), self.go("h")))
        bn.bind(on_release=lambda x: (setattr(self, "sel", 1 if cid == TOTAL_CELLS else cid + 1), self.go("h")))
        nav.add_widget(bp); nav.add_widget(Label(text=f"Место #{cid}", bold=True, color=C_DARK, size_hint_x=0.4)); nav.add_widget(bn)
        fm.add_widget(nav)

        fm.add_widget(Label(text="Номер улья:", color=C_DARK, bold=True, size_hint_y=None, height=dp(22)))
        i_num = TextInput(text=hnum, multiline=False, font_size="16sp", size_hint_y=None, height=dp(42))
        fm.add_widget(i_num)
        fm.add_widget(Label(text="Год матки:", color=C_DARK, bold=True, size_hint_y=None, height=dp(22)))
        i_yr = TextInput(text=qyr, multiline=False, font_size="16sp", size_hint_y=None, height=dp(42))
        fm.add_widget(i_yr)
        fm.add_widget(Label(text="Цвет метки:", color=C_DARK, bold=True, size_hint_y=None, height=dp(22)))
        s_col = Spinner(text=qcol if qcol in QUEEN_COLORS else "Без метки", values=list(QUEEN_COLORS.keys()), size_hint_y=None, height=dp(44), background_normal="", background_color=C_TAB_I, color=C_WHT)
        fm.add_widget(s_col)
        fm.add_widget(Label(text="Статус семьи:", color=C_DARK, bold=True, size_hint_y=None, height=dp(22)))
        s_st = Spinner(text=st if st in STATUS_LIST else "Норма", values=STATUS_LIST, size_hint_y=None, height=dp(44), background_normal="", background_color=C_TAB_I, color=C_WHT)
        fm.add_widget(s_st)
        fm.add_widget(Label(text="Заметки:", color=C_DARK, bold=True, size_hint_y=None, height=dp(22)))
        i_nt = TextInput(text=notes, multiline=True, font_size="15sp", size_hint_y=None, height=dp(96))
        fm.add_widget(i_nt)

        btns = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
        bs = FlatButton(text="Сохранить", bg_color=C_SUC)
        bc = FlatButton(text="Очистить", bg_color=C_DNG)
        def save(x):
            now = datetime.now().strftime("%d.%m.%Y %H:%M")
            self.db.conn.cursor().execute("UPDATE hives SET hive_num=?, queen_year=?, queen_color=?, status=?, notes=?, updated_at=? WHERE cell_id=?", (i_num.text.strip(), i_yr.text.strip(), s_col.text, s_st.text, i_nt.text.strip(), now, cid))
            self.db.conn.commit(); self.go("g")
        def clr(x):
            self.db.conn.cursor().execute("UPDATE hives SET hive_num='', queen_year='', queen_color='Без метки', status='Норма', notes='', updated_at='' WHERE cell_id=?", (cid,))
            self.db.conn.commit(); self.go("g")
        bs.bind(on_release=save); bc.bind(on_release=clr)
        btns.add_widget(bs); btns.add_widget(bc); fm.add_widget(btns)
        sc.add_widget(fm); self.box.add_widget(sc)

    def view_omsh(self):
        slots = self.db.conn.cursor().execute("SELECT slot_id, hive_num, frames FROM omsh ORDER BY slot_id").fetchall()
        temps = self.db.conn.cursor().execute("SELECT val, dt FROM temps ORDER BY id DESC LIMIT 15").fetchall()
        fam = sum(1 for s in slots if s[1]); frm = sum(s[2] for s in slots if s[1])
        sm = StyledBox(bg_color=(0.78, 0.88, 0.96, 1), size_hint_y=None, height=dp(38))
        sm.add_widget(Label(text=f"Зимует семей: {fam} | Рамок: {frm}", color=C_DARK, bold=True))
        self.box.add_widget(sm)

        tb = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6), padding=[0, dp(4), 0, 0])
        it = TextInput(hint_text="Темп. °C", multiline=False, size_hint_x=0.45)
        ba = FlatButton(text="Записать °C", bg_color=C_PRI, size_hint_x=0.30)
        bh = FlatButton(text="История", bg_color=C_TAB_I, size_hint_x=0.25)
        ba.bind(on_release=lambda x: (self.db.conn.cursor().execute("INSERT INTO temps (val, dt) VALUES (?, ?)", (it.text.strip(), datetime.now().strftime("%d.%m %H:%M"))), self.db.conn.commit(), self.go("o")) if it.text.strip() else None)
        bh.bind(on_release=lambda x: self.msg("Температура", "\n".join([f"{r[1]} — {r[0]} °C" for r in temps]) or "Нет замеров"))
        tb.add_widget(it); tb.add_widget(ba); tb.add_widget(bh); self.box.add_widget(tb)
        self.box.add_widget(Label(text=f"Посл: {temps[0][0]} °C ({temps[0][1]})" if temps else "Замеров нет", color=C_DARK, bold=True, font_size="13sp", size_hint_y=None, height=dp(24)))

        sc = ScrollView()
        gr = GridLayout(cols=3, spacing=dp(6), padding=[0, dp(4)], size_hint_y=None)
        gr.bind(minimum_height=gr.setter("height"))
        for sid, hnum, fr in slots:
            bg = C_OMSH if hnum else C_FREE
            txt = f"Место #{sid}\nУлей №{hnum}\nРамок: {fr}" if hnum else f"Место #{sid}\n— пусто —"
            b = FlatButton(text=txt, bg_color=bg, text_color=C_DARK, size_hint_y=None, height=dp(80), font_size="13sp", halign="center")
            b.bind(size=lambda i, v: setattr(i, "text_size", (v[0] - dp(8), None)))
            b.bind(on_release=lambda x, s=sid: self.pop_omsh(s))
            gr.add_widget(b)
        sc.add_widget(gr); self.box.add_widget(sc)

    def pop_omsh(self, sid):
        _, hnum, fr, _ = self.db.conn.cursor().execute("SELECT * FROM omsh WHERE slot_id=?", (sid,)).fetchone()
        bx = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(10))
        bx.add_widget(Label(text="Номер улья:", color=C_WHT, size_hint_y=None, height=dp(24)))
        ih = TextInput(text=hnum, multiline=False, size_hint_y=None, height=dp(42))
        bx.add_widget(ih)
        bx.add_widget(Label(text="Рамок в зиму:", color=C_WHT, size_hint_y=None, height=dp(24)))
        ifr = TextInput(text=str(fr) if fr else "", input_filter="int", multiline=False, size_hint_y=None, height=dp(42))
        bx.add_widget(ifr)
        btns = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        bo = FlatButton(text="Сохранить", bg_color=C_SUC)
        bd = FlatButton(text="Убрать", bg_color=C_DNG)
        btns.add_widget(bo); btns.add_widget(bd); bx.add_widget(btns)
        pp = Popup(title=f"Омшаник #{sid}", content=bx, size_hint=(0.88, 0.48))
        def ok(x):
            fv = int(ifr.text) if ifr.text.strip().isdigit() else 0
            if ih.text.strip(): self.db.conn.cursor().execute("UPDATE omsh SET hive_num=?, frames=?, updated_at=? WHERE slot_id=?", (ih.text.strip(), fv, datetime.now().strftime("%d.%m.%Y"), sid))
            else: self.db.conn.cursor().execute("UPDATE omsh SET hive_num='', frames=0, updated_at='' WHERE slot_id=?", (sid,))
            self.db.conn.commit(); pp.dismiss(); self.go("o")
        bo.bind(on_release=ok)
        bd.bind(on_release=lambda x: (self.db.conn.cursor().execute("UPDATE omsh SET hive_num='', frames=0, updated_at='' WHERE slot_id=?", (sid,)), self.db.conn.commit(), pp.dismiss(), self.go("o")))
        pp.open()

    def backup(self, x):
        p = os.path.join(self.user_data_dir, f"paseka100_bk_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db")
        shutil.copy2(self.db.path, p)
        self.msg("Копия создана", p)

    def msg(self, t, txt):
        bx = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        l = Label(text=txt, color=C_WHT, font_size="14sp")
        l.bind(size=lambda i, v: setattr(i, "text_size", (v[0] - dp(10), None)))
        b = FlatButton(text="OK", bg_color=C_PRI, size_hint_y=None, height=dp(40))
        bx.add_widget(l); bx.add_widget(b)
        pp = Popup(title=t, content=bx, size_hint=(0.85, 0.42))
        b.bind(on_release=pp.dismiss); pp.open()

if __name__ == "__main__":
    PasekaApp().run()
    
