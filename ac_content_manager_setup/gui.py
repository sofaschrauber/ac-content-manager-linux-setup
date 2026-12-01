"""Grafische Oberfläche. Die Arbeit macht das unveränderte Skript in vendor/."""
import os
import shutil
import signal
import sys
import time
import weakref
from pathlib import Path

from PySide6.QtCore import QProcess, QProcessEnvironment, Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel,
                               QMainWindow, QMessageBox, QPlainTextEdit, QPushButton, QSizeGrip,
                               QStackedWidget,
                               QVBoxLayout, QWidget)

from . import core
from .visuals import BAR_HEIGHT, Backdrop, GlassCard, Line, Track

SCRIPT = Path(__file__).parent / "vendor" / "assetto-corsa-setup"

GRAY, ORANGE, GREEN, RED, MUTED = "#6b7388", "#ff8a3d", "#4ac27f", "#ff6b6b", "#aab2c3"

STYLE = """
QWidget { color: #eceef2; }
QDialog, QDialog QWidget { background: #14161a; }
QFrame#glass { background: rgba(0, 0, 0, 190); border: 1px solid rgba(255, 255, 255, 40); }
QFrame#glass QWidget { background: transparent; }
QFrame#row { border: none; border-bottom: 1px solid rgba(255, 255, 255, 45); }
QCheckBox::indicator { width: 15px; height: 15px; background: rgba(255, 255, 255, 25); border: 1px solid rgba(255, 255, 255, 120); }
QCheckBox::indicator:checked { background: #ff8a3d; border-color: #ff8a3d; }
QCheckBox { spacing: 9px; }
QPushButton { background: rgba(255, 255, 255, 22); border: 1px solid rgba(255, 255, 255, 90);
              border-radius: 10px; padding: 9px 22px; min-height: 18px; color: #ffffff; }
QPushButton:hover { background: rgba(255, 255, 255, 48); }
QPushButton#primary { border: none; color: #10131a; background: #ff8a3d; font-weight: 600; padding: 11px 30px; }
QPushButton#primary:hover { background: #ff9d5c; }
QPushButton#primary:disabled { color: rgba(255, 255, 255, 90); background: rgba(255, 255, 255, 18); }
QPushButton#danger { border: none; color: #ffffff; background: #d9534f; font-weight: 600; padding: 11px 30px; }
QPushButton#danger:hover { background: #e8645f; }
QPushButton#wbtn, QPushButton#wclose { background: transparent; border: none; border-radius: 8px; padding: 4px 11px; min-height: 18px; font-size: 15px; }
QPushButton#wbtn:hover, QPushButton#wclose:hover { background: rgba(255, 255, 255, 55); }
QPushButton#wclose:hover { background: #d9534f; }
QPushButton#link { background: transparent; border: none; color: #aab2c3; text-align: left; padding: 4px 0; }
QPushButton#link:hover { color: #ffffff; }
QComboBox { background: rgba(255, 255, 255, 25); border: 1px solid rgba(255, 255, 255, 80); padding: 4px 8px; }
QComboBox QAbstractItemView { background: #1c2030; selection-background-color: #34405a; }
QPlainTextEdit { background: rgba(0, 0, 0, 120); border: none; font-family: monospace; color: #c3c9d6; }
"""


class Text(QLabel):
    """Beschriftung. upper=True zeigt Großbuchstaben, ohne den Text selbst zu ändern.
    Die Schriftgröße wächst mit dem Fenster (siehe rescale_all)."""

    _all = weakref.WeakSet()
    _scale = 1.0

    @classmethod
    def rescale_all(cls, factor):
        cls._scale = factor
        for label in list(cls._all):
            label.rescale()

    def rescale(self):
        font = self.font()
        font.setPixelSize(max(1, round(self.base * Text._scale)))
        self.setFont(font)

    def __init__(self, text="", size=13, weight=QFont.Light, spacing=0.0, color=None, upper=False, wrap=False):
        super().__init__(text)
        self.base = size
        Text._all.add(self)
        font = QFont()
        font.setPixelSize(size)
        font.setWeight(weight)
        if spacing:
            font.setLetterSpacing(QFont.AbsoluteSpacing, spacing)
        if upper:
            font.setCapitalization(QFont.AllUppercase)
        self.setFont(font)
        self.rescale()
        if color:
            self.setStyleSheet(f"color:{color};")
        self.setWordWrap(wrap)


def glass(widget_layout=QVBoxLayout):
    frame = GlassCard()
    lay = widget_layout(frame)
    lay.setContentsMargins(18, 16, 18, 16)
    lay.setSpacing(8)
    return frame, lay


def heading(text):
    return Text(text, 11, QFont.Normal, 2.5, MUTED, upper=True)


class Page(QWidget):
    """Gerüst: links die Milchglas-Karte, rechts freie Fläche über dem Foto, unten die dunkle Leiste."""

    def __init__(self, title):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.body = QHBoxLayout()
        self.card = GlassCard()
        self.left = QVBoxLayout(self.card)
        self.left.setSpacing(12)
        self.right = QVBoxLayout()
        self.right.setSpacing(12)
        self.body.addWidget(self.card, 0, Qt.AlignVCenter)
        self.body.addStretch(1)
        self.body.addLayout(self.right)
        outer.addLayout(self.body, 1)
        self.bar = QWidget()
        self.bar_layout = QHBoxLayout(self.bar)
        outer.addWidget(self.bar)
        self.left.addWidget(Text(f"Content Manager · V {core.VERSION}", 12, QFont.Light, 3, MUTED, upper=True))
        self.left.addWidget(Text(title, 20, QFont.Light, 4, upper=True))
        self.apply_scale(1.0)

    def apply_scale(self, s):
        self.card.setFixedWidth(int(440 * s))
        m = int(40 * s)
        self.body.setContentsMargins(m, int(48 * s), m, int(26 * s))
        self.left.setContentsMargins(int(32 * s), int(28 * s), int(32 * s), int(28 * s))
        self.bar.setFixedHeight(int(BAR_HEIGHT * s))
        self.bar_layout.setContentsMargins(int(40 * s), int(24 * s), int(40 * s), int(20 * s))


class CheckRow(QWidget):
    def __init__(self):
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(10)
        self.mark = Text("·", 13, QFont.Bold)
        self.mark.setFixedSize(24, 24)
        self.mark.setAlignment(Qt.AlignCenter)
        self.text = Text("", 13, QFont.Normal, wrap=True)
        row.addWidget(self.mark, 0, Qt.AlignTop)
        row.addWidget(self.text, 1)

    def set(self, state, text):
        mark, color = {"ok": ("✓", GREEN), "bad": ("✗", RED), "warn": ("!", ORANGE)}.get(state, ("·", GRAY))
        self.mark.setText(mark)
        self.mark.setStyleSheet(f"color:{color};background:rgba(255,255,255,28);border-radius:12px;")
        self.text.setText(text)


class StartPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window_ = window
        self.pre = None
        self.manual = None
        self.pick_note = ""
        page = Page("Einrichtung")
        self.page = page
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(page)
        left = page.left

        left.addSpacing(8)
        left.addWidget(heading("Dein System"))
        self.row_steam, self.row_game, self.row_tools = CheckRow(), CheckRow(), CheckRow()
        for r in (self.row_steam, self.row_game, self.row_tools):
            left.addWidget(r)
        self.pick = QPushButton("Spielordner selbst wählen …")
        self.pick.clicked.connect(self._pick)
        left.addWidget(self.pick, 0, Qt.AlignLeft)
        left.addSpacing(8)
        left.addWidget(heading("Was gleich passiert"))
        for text in ("Proton wird für das Spiel eingerichtet.",
                     "Der Content Manager und die Grafik-Erweiterung CSP werden installiert.",
                     "Das Spiel startet einmal von selbst, damit Linux die Windows-Umgebung aufbauen kann.",
                     "Steam wird dafür kurz geschlossen.",
                     "Das Original-Startprogramm des Spiels bleibt als Datei erhalten."):
            left.addWidget(Text("•  " + text, 12, QFont.Light, wrap=True))
        left.addStretch(1)

        self.adv, adv_lay = glass()
        self.adv.setFixedWidth(470)
        prow = QHBoxLayout()
        prow.addWidget(Text("Proton-Version", 13, QFont.Normal))
        self.combo = QComboBox()
        self.combo.addItems(core.PROTON_CHOICES)
        self.combo.setToolTip("Die erste Version wird empfohlen. Läuft das Spiel damit nicht, "
                              "hilft vielleicht die zweite.")
        prow.addWidget(self.combo)
        prow.addStretch(1)
        adv_lay.addLayout(prow)
        self.csp = QCheckBox("Grafik-Erweiterung CSP installieren (empfohlen)")
        self.csp.setChecked(True)
        self.fresh = QCheckBox("Windows-Umgebung neu aufbauen (nur bei Problemen)")
        self.fresh.setStyleSheet("QCheckBox { }")
        adv_lay.addWidget(self.csp)
        adv_lay.addWidget(self.fresh)
        self.adv.hide()
        page.right.addWidget(self.adv, 0, Qt.AlignTop | Qt.AlignRight)
        page.right.addStretch(1)

        bar = page.bar_layout
        col = QVBoxLayout()
        col.setSpacing(6)
        self.hint = Text("", 12, QFont.Light, color=MUTED, wrap=True)
        col.addWidget(self.hint)
        links = QHBoxLayout()
        self.adv_button = QPushButton("Erweitert anzeigen")
        self.adv_button.setObjectName("link")
        self.adv_button.clicked.connect(self._toggle_adv)
        self.full_button = QPushButton("Vollbild (F11)")
        self.full_button.setObjectName("link")
        self.full_button.clicked.connect(window.toggle_fullscreen)
        links.addWidget(self.adv_button)
        links.addSpacing(18)
        links.addWidget(self.full_button)
        links.addStretch(1)
        col.addStretch(1)
        col.addLayout(links)
        bar.addLayout(col, 1)
        self.uninstall = QPushButton("Deinstallieren …")
        self.uninstall.setObjectName("link")
        self.uninstall.clicked.connect(window.show_uninstall)
        self.launch = QPushButton("Assetto Corsa starten")
        self.launch.clicked.connect(window.launch_game)
        self.start = QPushButton("Jetzt einrichten")
        self.start.setObjectName("primary")
        self.start.clicked.connect(self._start)
        for b in (self.uninstall, self.launch, self.start):
            bar.addWidget(b, 0, Qt.AlignVCenter)
            bar.addSpacing(10)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(3000)
        self.refresh()

    def apply_scale(self, s):
        self.page.apply_scale(s)
        self.adv.setFixedWidth(int(470 * s))

    def _toggle_adv(self):
        show = not self.adv.isVisible()
        self.adv.setVisible(show)
        self.adv_button.setText("Erweitert ausblenden" if show else "Erweitert anzeigen")

    def game(self):
        return self.manual or (self.pre.game_dir if self.pre else None)

    def options(self):
        game = self.game()
        return core.Options(proton=self.combo.currentText(), install_csp=self.csp.isChecked(),
                            fresh=self.fresh.isChecked(), ac_path=str(game) if game else "")

    def _pick(self):
        start = str(self.pre.steam_dir) if self.pre and self.pre.steam_dir else str(Path.home())
        chosen = QFileDialog.getExistingDirectory(self, "Ordner „assettocorsa“ wählen", start)
        if not chosen:
            return
        game = core.resolve_game_dir(chosen)
        if game:
            self.manual, self.pick_note = game, ""
        else:
            self.manual = None
            self.pick_note = ("In diesem Ordner liegt kein Assetto Corsa. Wähle den Ordner „assettocorsa“ "
                              "(darin liegt die Datei acs.exe).")
        self.refresh()

    def refresh(self):
        pre = self.pre = core.run_preflight()
        if pre.steam_dir:
            self.row_steam.set("ok", f"{pre.steam_kind} gefunden")
        else:
            self.row_steam.set("bad", "Steam wurde nicht gefunden. Installiere Steam und starte es einmal.")
        game = self.game()
        if game:
            self.row_game.set("ok", f"Assetto Corsa {'von dir gewählt' if self.manual else 'gefunden'}: {game}")
        else:
            self.row_game.set("bad", self.pick_note or "Assetto Corsa wurde nicht gefunden. Installiere es in "
                                                       "Steam oder wähle den Spielordner selbst.")
        self.pick.setVisible(not pre.game_dir)
        if pre.missing_tools:
            self.row_tools.set("bad", "Es fehlen Hilfsprogramme: " + ", ".join(pre.missing_tools))
        elif not pre.has_protontricks:
            self.row_tools.set("warn", "„protontricks“ fehlt. Es geht trotzdem weiter, aber die Schriften "
                                       "werden übersprungen und der Content Manager sieht evtl. schlecht aus.")
        else:
            self.row_tools.set("ok", "Alle Hilfsprogramme sind da")
        ready = pre.steam_dir is not None and game is not None and not pre.missing_tools
        self.start.setEnabled(ready)
        set_up = core.is_set_up(game)
        self.launch.setVisible(set_up)
        self.uninstall.setVisible(set_up)
        self.hint.setText("" if ready else "Sobald alles grün ist, kannst du starten.")

    def _start(self):
        self.window_.begin(self.options())


def fmt_time(seconds):
    seconds = int(seconds)
    return f"{seconds // 60}:{seconds % 60:02d}"


class RunPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window_ = window
        self.opts = None
        self.tracker = None
        self.step_start = {}
        self.step_time = {}
        self.last_output = time.time()
        self.activity = ""
        self.pulse = 0.0
        page = Page("Einrichtung läuft")
        self.page = page
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(page)
        left = page.left

        nums = QHBoxLayout()
        nums.setSpacing(26)
        self.step_num = Text("0/0", 32, QFont.Light)
        self.elapsed = Text("00:00", 32, QFont.Light)
        for value, name in ((self.step_num, "Schritt"), (self.elapsed, "Zeit")):
            box = QVBoxLayout()
            box.setSpacing(0)
            box.addWidget(value)
            box.addWidget(Text(name, 11, QFont.Light, 1.5, MUTED, upper=True))
            nums.addLayout(box)
        nums.addStretch(1)
        left.addSpacing(6)
        left.addLayout(nums)
        left.addSpacing(8)

        self.rows = {}
        for i, (title, _hint, _pat) in enumerate(core.STEPS):
            row = QFrame()
            row.setObjectName("row")
            h = QHBoxLayout(row)
            h.setContentsMargins(0, 7, 0, 7)
            h.setSpacing(12)
            mark = Text("·", 14, QFont.Normal)
            mark.setFixedWidth(16)
            name = Text(title, 13, QFont.Normal, 0.4, upper=True, wrap=True)
            t = Text("", 13, QFont.Light, color=MUTED)
            h.addWidget(mark, 0, Qt.AlignTop)
            h.addWidget(name, 1)
            h.addWidget(t)
            left.addWidget(row)
            self.rows[i] = (row, mark, name, t)
        left.addStretch(1)

        self.tcard, tlay = glass()
        self.track = Track()
        tlay.addWidget(self.track)
        page.right.addWidget(self.tcard, 0, Qt.AlignRight)
        self.log_card = QWidget()   # ohne Rahmen
        log_lay = QVBoxLayout(self.log_card)
        log_lay.setContentsMargins(0, 0, 0, 0)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(5000)
        log_lay.addWidget(self.log)
        self.log_card.hide()
        page.right.addWidget(self.log_card, 0, Qt.AlignRight)
        page.right.addStretch(1)

        bar = page.bar_layout
        col = QVBoxLayout()
        col.setSpacing(8)
        self.headline = Text("Die Einrichtung läuft …", 19, QFont.Light, 2, upper=True)
        col.addWidget(self.headline)
        self.line = Line()
        col.addWidget(self.line)
        self.info = Text("", 12, QFont.Light, color=MUTED, wrap=True)
        col.addWidget(self.info)
        live = QHBoxLayout()
        live.setSpacing(30)
        self.live = {}
        for key, name in (("work", "Arbeitet"), ("last", "Letzte Meldung"), ("step", "Dieser Schritt")):
            label = Text("–", 12, QFont.Normal, 1, upper=True)
            box = QHBoxLayout()
            box.setSpacing(8)
            box.addWidget(Text(name, 12, QFont.Light, 1, MUTED, upper=True))
            box.addWidget(label)
            box.addStretch(1)
            live.addLayout(box, 2 if key == "work" else 1)
            self.live[key] = label
        col.addLayout(live)
        bar.addLayout(col, 1)
        side = QVBoxLayout()
        self.detail_button = QPushButton("Details anzeigen")
        self.detail_button.setObjectName("link")
        self.detail_button.clicked.connect(self._toggle_log)
        self.cancel = QPushButton("Abbrechen")
        self.cancel.clicked.connect(window.cancel)
        side.addWidget(self.detail_button, 0, Qt.AlignRight)
        side.addWidget(self.cancel, 0, Qt.AlignRight)
        bar.addSpacing(20)
        bar.addLayout(side)

        self.track.moved.connect(self.line.set_value)
        self.anim = QTimer(self)
        self.anim.timeout.connect(self._anim)

    def apply_scale(self, s):
        self.page.apply_scale(s)
        self.tcard.setFixedSize(int(290 * s), int(210 * s))
        self.log_card.setFixedSize(int(470 * s), int(300 * s))

    def _toggle_log(self):
        show = not self.log_card.isVisible()
        self.log_card.setVisible(show)
        self.detail_button.setText("Details ausblenden" if show else "Details anzeigen")

    def prepare(self, opts):
        self.opts = opts
        self.log.clear()
        self.info.setText("")
        self.headline.setText("Wird gestartet …")
        self.step_start, self.step_time = {}, {}
        self.last_output = time.time()
        self.activity = ""
        self.line.set_value(0)
        self.track.reset()
        self.track.start()
        self.anim.start(1000)
        visible = core.visible_steps(opts)
        self.step_num.setText(f"0/{len(visible)}")
        for i, (row, mark, _name, t) in self.rows.items():
            row.setVisible(i in visible)
            self._style(mark, "todo")
            t.setText("")
        for value in self.live.values():
            value.setText("–")
        self.live["work"].setText("Wird gestartet …")

    @staticmethod
    def _style(mark, state):
        text, color = {"done": ("✓", GREEN), "run": ("▶", ORANGE), "fail": ("✗", RED)}.get(state, ("·", GRAY))
        mark.setText(text)
        mark.setStyleSheet(f"color:{color};")

    def note_output(self):
        self.last_output = time.time()

    def update_view(self, tracker, opts, failed=False):
        self.tracker = tracker
        now = time.time()
        for i, (_row, mark, name, t) in self.rows.items():
            if i == tracker.current and i not in self.step_start:
                self.step_start[i] = now
            if i in tracker.done:
                self._style(mark, "done")
                name.setStyleSheet("color:#c9ced9;")
                if i in self.step_start and i not in self.step_time:
                    self.step_time[i] = now - self.step_start[i]
                if i in self.step_time:
                    t.setText(fmt_time(self.step_time[i]))
            elif i == tracker.current:
                self._style(mark, "fail" if failed else "run")
                name.setStyleSheet(f"color:{RED if failed else ORANGE};font-weight:600;")
            else:
                self._style(mark, "todo")
                name.setStyleSheet("color:#a3abbd;")
        shown = core.visible_steps(opts)
        if tracker.current in shown:
            n = shown.index(tracker.current) + 1
            self.headline.setText(f"Schritt {n} · {core.STEPS[tracker.current][0]} …")
            self.step_num.setText(f"{n}/{len(shown)}")
        lines = []
        if tracker.current is not None:
            hint = core.STEPS[tracker.current][1]
            if hint:
                lines.append(hint)
        if tracker.percent is not None:
            lines.append(f"Download: {tracker.percent:.0f} %")
        elif tracker.detail and tracker.current is not None:
            lines.append(tracker.detail)
        self.info.setText("\n".join(lines))
        self._refresh_track(shown)

    def _refresh_track(self, shown):
        tracker = self.tracker
        if tracker is None:
            return
        done = tracker.fraction(self.opts)
        started = self.step_start.get(tracker.current)
        waited = time.time() - started if started else 0
        target = core.creep_fraction(done, len(shown), waited) if tracker.current is not None else done
        count_done = len([i for i in shown if i in tracker.done])
        self.track.set_target(target, f"Runde {min(count_done + 1, len(shown))} von {len(shown)}")

    def finish_view(self, ok):
        self.anim.stop()
        self.track.set_target(1.0 if ok else self.track.target)
        if ok:
            self.track.shown = 1.0
            self.line.set_value(1.0)
        self.track.stop()
        self.track.update()

    def _anim(self):
        """Einmal pro Sekunde: Live-Anzeige auffrischen."""
        if self.tracker is None:
            return
        pid = self.window_.group_id()
        if pid:
            text = core.describe_activity(core.running_names(pid))
            self.activity = text or self.activity
        self.live["work"].setText(self.activity or "Das Skript arbeitet")
        self.live["last"].setText(f"vor {int(time.time() - self.last_output)} s")
        started = self.step_start.get(self.tracker.current)
        if started:
            self.live["step"].setText(fmt_time(time.time() - started))
        self._refresh_track(core.visible_steps(self.opts))
        self.pulse = 1 - self.pulse
        row = self.rows.get(self.tracker.current)
        if row and self.tracker.current not in self.tracker.done:
            row[1].setStyleSheet(f"color:{ORANGE if self.pulse else '#a8672f'};")


class ResultPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window_ = window
        page = Page("Ergebnis")
        self.page = page
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(page)
        left = page.left
        left.addSpacing(10)
        self.headline = Text("", 24, QFont.Light, 2, upper=True, wrap=True)
        left.addWidget(self.headline)
        self.message = Text("", 14, QFont.Normal, wrap=True)
        left.addWidget(self.message)
        self.warnings = Text("", 12, QFont.Light, color=ORANGE, wrap=True)
        left.addWidget(self.warnings)
        left.addStretch(1)

        self.log_card = QWidget()   # ohne Rahmen
        log_lay = QVBoxLayout(self.log_card)
        log_lay.setContentsMargins(0, 0, 0, 0)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        log_lay.addWidget(self.log)
        self.log_card.hide()
        page.right.addWidget(self.log_card, 0, Qt.AlignRight)
        page.right.addStretch(1)

        bar = page.bar_layout
        self.detail_button = QPushButton("Details anzeigen")
        self.detail_button.setObjectName("link")
        self.detail_button.clicked.connect(self._toggle_log)
        bar.addWidget(self.detail_button, 0, Qt.AlignVCenter)
        bar.addStretch(1)
        self.launch = QPushButton("Assetto Corsa starten")
        self.launch.setObjectName("primary")
        self.launch.clicked.connect(window.launch_game)
        self.again = QPushButton("Noch einmal versuchen")
        self.again.setObjectName("primary")
        self.again.clicked.connect(window.show_start)
        self.back = QPushButton("Zur Startseite")
        self.back.clicked.connect(window.show_start)
        close = QPushButton("Schließen")
        close.clicked.connect(window.close)
        for b in (self.launch, self.again, self.back, close):
            bar.addWidget(b, 0, Qt.AlignVCenter)
            bar.addSpacing(10)

    def apply_scale(self, s):
        self.page.apply_scale(s)
        self.log_card.setFixedSize(int(470 * s), int(420 * s))

    def _toggle_log(self):
        show = not self.log_card.isVisible()
        self.log_card.setVisible(show)
        self.detail_button.setText("Details ausblenden" if show else "Details anzeigen")

    def show_result(self, ok, message, warnings, log_text, headline=None, can_launch=True):
        self.headline.setText(headline or ("Fertig" if ok else "Das hat nicht geklappt"))
        self.message.setText(message)
        self.warnings.setText("\n\n".join("Hinweis: " + w for w in warnings))
        self.warnings.setVisible(bool(warnings))
        self.log.setPlainText(log_text)
        self.launch.setVisible(ok and can_launch)
        self.again.setVisible(not ok)
        self.back.setVisible(ok and not can_launch)


class UninstallPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window_ = window
        self.game = None
        self.plan = None
        page = Page("Deinstallieren")
        self.page = page
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(page)
        left = page.left
        left.addSpacing(8)
        left.addWidget(heading("Das wird entfernt"))
        self.list = Text("", 12, QFont.Normal, wrap=True)
        left.addWidget(self.list)
        self.with_prefix = QCheckBox("Auch meine Einstellungen löschen")
        self.with_prefix.toggled.connect(self._fill)
        self.prefix_note = Text("Das ist die Windows-Umgebung mit Setups, Bestzeiten und Spieleinstellungen.",
                                12, QFont.Light, color=MUTED, wrap=True)
        left.addSpacing(6)
        left.addWidget(self.with_prefix)
        left.addWidget(self.prefix_note)
        left.addSpacing(8)
        left.addWidget(heading("Das bleibt"))
        left.addWidget(Text("–  Das Spiel selbst, deine Autos, Strecken und Mods\n"
                            "–  GE-Proton und die Proton-Einstellung in Steam (Spiel, Eigenschaften, "
                            "Kompatibilität)", 12, QFont.Light, wrap=True))
        left.addStretch(1)
        page.right.addStretch(1)
        bar = page.bar_layout
        self.hint = Text("", 12, QFont.Light, color=MUTED, wrap=True)
        bar.addWidget(self.hint, 1)
        back = QPushButton("Zurück")
        back.clicked.connect(window.show_start)
        self.go = QPushButton("Jetzt deinstallieren")
        self.go.setObjectName("danger")
        self.go.clicked.connect(lambda: window.do_uninstall(self.game, self.plan, self.with_prefix.isChecked()))
        bar.addWidget(back, 0, Qt.AlignVCenter)
        bar.addSpacing(10)
        bar.addWidget(self.go, 0, Qt.AlignVCenter)

    def apply_scale(self, s):
        self.page.apply_scale(s)

    def load(self, game):
        self.game = game
        self.plan = core.plan_uninstall(game)
        self.with_prefix.setChecked(False)
        self.with_prefix.setVisible(bool(self.plan.prefix))
        self.prefix_note.setVisible(bool(self.plan.prefix))
        self._fill()

    def _fill(self):
        self.hint.setText("Vor dem Löschen der Einstellungen wird noch einmal nachgefragt."
                          if self.with_prefix.isChecked() else "")
        lines = self.plan.lines(self.with_prefix.isChecked()) if self.plan else []
        self.list.setText("\n".join("–  " + line for line in lines) or "Nichts gefunden, das entfernt werden müsste.")


class MainWindow(QMainWindow):
    def __init__(self, script=SCRIPT):
        super().__init__()
        self.script = Path(script)
        self.setWindowTitle("Assetto Corsa Content Manager für Linux einrichten")
        self.setWindowFlag(Qt.FramelessWindowHint, True)   # kein Rahmen, eigene Knöpfe oben rechts
        self.resize(1280, 720)
        self.setMinimumSize(900, 640)
        self.scale = 0.0
        central = Backdrop(core.background_path())
        self.backdrop = central
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        self.stack = QStackedWidget()
        self.start_page = StartPage(self)
        self.run_page = RunPage(self)
        self.result_page = ResultPage(self)
        self.uninstall_page = UninstallPage(self)
        for p in (self.start_page, self.run_page, self.result_page, self.uninstall_page):
            self.stack.addWidget(p)
        root.addWidget(self.stack, 1)
        self.setCentralWidget(central)
        self.buttons = QWidget(central)
        brow = QHBoxLayout(self.buttons)
        brow.setContentsMargins(0, 0, 0, 0)
        brow.setSpacing(2)
        for text, tip, slot, name in (("—", "Minimieren", self.showMinimized, "wbtn"),
                                      ("⛶", "Vollbild (F11)", self.toggle_fullscreen, "wbtn"),
                                      ("✕", "Schließen", self.close, "wbtn")):
            b = QPushButton(text)
            b.setObjectName("wclose" if text == "✕" else name)
            b.setToolTip(tip)
            b.setFocusPolicy(Qt.NoFocus)
            b.clicked.connect(slot)
            brow.addWidget(b)
        self.buttons.adjustSize()
        self.grip = QSizeGrip(central)
        QShortcut(QKeySequence("F11"), self, activated=self.toggle_fullscreen)
        QShortcut(QKeySequence("Esc"), self, activated=lambda: self.isFullScreen() and self.leave_fullscreen())

        self._rescale(max(0.8, min(1.6, self.height() / 860)))
        self.proc = None
        self.buffer = b""
        self.cancelled = False
        self.started_at = 0
        self.clock = QTimer(self)
        self.clock.timeout.connect(self._tick)

    def _rescale(self, raw):
        """Schrift wächst nur wenig mit dem Fenster, Karten und Abstände etwas mehr."""
        self.scale = raw
        font_scale = 0.88 * (1 + 0.35 * (raw - 1))
        layout_scale = 1 + 0.5 * (raw - 1)
        base = QFont()
        base.setPixelSize(round(13 * font_scale))
        self.setFont(base)
        Text.rescale_all(font_scale)
        self.backdrop.bar_height = int(BAR_HEIGHT * layout_scale)
        for page in (self.start_page, self.run_page, self.result_page, self.uninstall_page):
            page.apply_scale(layout_scale)

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.leave_fullscreen()
        else:
            self.showFullScreen()

    def leave_fullscreen(self):
        """Zurück ins Fenster: normale Größe, mittig auf dem Bildschirm."""
        # Unter Wayland darf ein Programm seine Position nicht selbst setzen. Das Fenster wird deshalb
        # neu angezeigt, damit KDE es wie ein neues Fenster platziert. Unter X11 zentriert _center es.
        self.hide()
        self.setWindowState(Qt.WindowNoState)
        self.resize(1280, 720)
        self.show()
        QTimer.singleShot(50, self._center)

    def _center(self):
        screen = self.screen()
        if screen is None:
            return
        area = screen.availableGeometry()
        self.move(area.x() + (area.width() - self.width()) // 2,
                  area.y() + (area.height() - self.height()) // 2)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        scale = max(0.8, min(1.6, self.height() / 860))
        if abs(scale - self.scale) > 0.01:
            self._rescale(scale)
        w, h = self.backdrop.width(), self.backdrop.height()
        self.buttons.move(w - self.buttons.width() - 14, 10)
        self.buttons.raise_()
        self.grip.move(w - self.grip.width(), h - self.grip.height())
        self.grip.setVisible(not self.isFullScreen())
        self.grip.raise_()

    def launch_game(self):
        QDesktopServices.openUrl(QUrl(core.STEAM_START_URL))

    # --- Deinstallation ---
    def confirm(self, text):
        return QMessageBox.question(self, "Deinstallieren", text) == QMessageBox.Yes

    def show_uninstall(self):
        game = self.start_page.game()
        if not game:
            return
        self.start_page.timer.stop()
        self.uninstall_page.load(game)
        self.stack.setCurrentWidget(self.uninstall_page)

    def do_uninstall(self, game, plan, with_prefix):
        if core.game_is_running():
            self.result_page.show_result(False, "Assetto Corsa oder der Content Manager läuft noch. "
                                                "Beende beide und versuche es noch einmal.", [], "")
            self.stack.setCurrentWidget(self.result_page)
            return
        if with_prefix and not self.confirm("Wirklich auch die Windows-Umgebung löschen? Deine Setups, "
                                            "Bestzeiten und Spieleinstellungen sind danach weg."):
            return
        done, errors = core.run_uninstall(game, plan, with_prefix)
        log = "\n".join(done + errors)
        if errors:
            self.result_page.show_result(False, "Nicht alles ließ sich entfernen. Unter „Details“ steht, was "
                                                "genau.", [], log)
        else:
            self.result_page.show_result(
                True, "Alles entfernt. Das Spiel startet wieder mit dem normalen Startprogramm. "
                      "Die Proton-Einstellung in Steam bleibt, falls du sie auch zurücksetzen willst "
                      "(Spiel, Eigenschaften, Kompatibilität).", [], log, headline="Deinstalliert",
                can_launch=False)
        self.stack.setCurrentWidget(self.result_page)

    # --- Ablauf ---
    def show_start(self):
        self.stack.setCurrentWidget(self.start_page)
        self.start_page.timer.start(3000)
        self.start_page.refresh()

    def begin(self, opts):
        self.opts = opts
        self.tracker = core.Tracker()
        self.cancelled = False
        self.buffer = b""
        self.log_lines = []
        self.start_page.timer.stop()
        self.run_page.prepare(opts)
        self.stack.setCurrentWidget(self.run_page)
        self.run_page.cancel.setEnabled(True)

        self.proc = QProcess(self)
        self.proc.setProcessChannelMode(QProcess.MergedChannels)
        env = QProcessEnvironment()
        for k, v in core.clean_env(os.environ).items():
            env.insert(k, v)
        self.proc.setProcessEnvironment(env)
        setsid = shutil.which("setsid")
        args = ["bash", str(self.script), *core.build_args(opts)]
        program = setsid if setsid else "bash"
        if not setsid:
            args = args[1:]
        self.proc.readyRead.connect(self._on_data)
        self.proc.finished.connect(self._on_finished)
        self.proc.errorOccurred.connect(self._on_error)
        self.started_at = time.time()
        self.clock.start(1000)
        self._tick()
        self.proc.start(program, args)

    def _tick(self):
        s = int(time.time() - self.started_at)
        self.run_page.elapsed.setText(f"{s // 60:02d}:{s % 60:02d}")

    def group_id(self):
        if self.proc and self.proc.state() != QProcess.NotRunning:
            return int(self.proc.processId())
        return 0

    def _on_data(self):
        self.run_page.note_output()
        self.buffer += bytes(self.proc.readAll())
        parts = self.buffer.replace(b"\r", b"\n").split(b"\n")
        self.buffer = parts.pop()
        for raw in parts:
            self._line(raw.decode("utf-8", "replace"))
        self.run_page.update_view(self.tracker, self.opts)

    def _line(self, text):
        self.tracker.feed(text)
        if text.strip() and not (core._PERCENT.search(text) and "#" in text):
            self.log_lines.append(text)
            self.run_page.log.appendPlainText(text)

    def cancel(self):
        if not self.proc or self.proc.state() == QProcess.NotRunning:
            return
        self.cancelled = True
        self.run_page.cancel.setEnabled(False)
        try:
            os.killpg(self.proc.processId(), signal.SIGTERM)
        except (OSError, ProcessLookupError):
            self.proc.terminate()
        # Das Spiel startet Steam selbst, es hängt nicht an unserem Skript: dessen Sitzung auch beenden.
        QProcess.startDetached("pkill", ["-f", f"SteamLaunch AppId={core.APP_ID}"])

    def _on_error(self, error):
        if error == QProcess.FailedToStart:
            self.tracker.error = ("Das Einrichtungs-Skript konnte nicht gestartet werden. "
                                  "Es fehlt vermutlich das Programm „bash“.")
            self._finish(False)

    def _on_finished(self, code, status):
        if self.buffer:
            self._line(self.buffer.decode("utf-8", "replace"))
            self.buffer = b""
        ok = code == 0 and status == QProcess.NormalExit and self.tracker.error is None
        self._finish(ok)

    def _finish(self, ok):
        self.clock.stop()
        self.tracker.finish(ok)
        self.run_page.finish_view(ok)
        self.run_page.update_view(self.tracker, self.opts, failed=not ok)
        if ok:
            message = ("Alles ist eingerichtet. Starte jetzt Assetto Corsa. "
                       "Es öffnet sich der Content Manager.")
        elif self.cancelled:
            message = ("Die Einrichtung wurde abgebrochen. Steam kann dabei geschlossen geblieben sein. "
                       "Starte es bei Bedarf selbst.")
        else:
            message = self.tracker.error
        self.result_page.show_result(ok, message, self.tracker.warnings, "\n".join(self.log_lines))
        self.stack.setCurrentWidget(self.result_page)


def main():
    app = QApplication(sys.argv)
    app.setDesktopFileName("Assetto-Corsa-Content-Manager-einrichten")   # feste Kennung für KDE (Fensterregeln, Symbol)
    app.setStyleSheet(STYLE)
    window = MainWindow()
    window.showFullScreen()
    sys.exit(app.exec())
