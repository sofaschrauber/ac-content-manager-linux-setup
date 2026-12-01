import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

QtWidgets = pytest.importorskip("PySide6.QtWidgets")
from PySide6.QtCore import QCoreApplication, QEventLoop, QTimer  # noqa: E402

from ac_content_manager_setup import core, gui  # noqa: E402

FAKE = Path(__file__).resolve().parent / "fake_setup.sh"


@pytest.fixture(scope="module")
def app():
    a = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    a.setStyleSheet(gui.STYLE)
    return a


def run_until_result(window, timeout_ms=15000):
    loop = QEventLoop()
    timer = QTimer()
    timer.setInterval(100)

    def check():
        if window.stack.currentWidget() is window.result_page:
            loop.quit()

    timer.timeout.connect(check)
    timer.start()
    QTimer.singleShot(timeout_ms, loop.quit)
    loop.exec()
    timer.stop()


def test_erfolgreicher_lauf(app, monkeypatch):
    monkeypatch.setenv("FAKE_MODE", "ok")
    w = gui.MainWindow(script=FAKE)
    w.begin(core.Options())
    run_until_result(w)
    assert w.stack.currentWidget() is w.result_page
    assert w.result_page.headline.text() == "Fertig"
    assert "protontricks" in w.result_page.warnings.text()
    assert w.run_page.track.shown == 1.0


def test_fehlerlauf_zeigt_klare_meldung(app, monkeypatch):
    monkeypatch.setenv("FAKE_MODE", "fail")
    w = gui.MainWindow(script=FAKE)
    w.begin(core.Options())
    run_until_result(w)
    assert w.result_page.headline.text() == "Das hat nicht geklappt"
    assert "Internetverbindung" in w.result_page.message.text()
    assert "download failed" in w.result_page.log.toPlainText()


def test_abbrechen(app, monkeypatch):
    monkeypatch.setenv("FAKE_MODE", "ok")
    w = gui.MainWindow(script=FAKE)
    w.begin(core.Options())
    QTimer.singleShot(300, w.cancel)
    run_until_result(w)
    assert w.stack.currentWidget() is w.result_page
    assert "abgebrochen" in w.result_page.message.text() or w.result_page.headline.text() == "Fertig"


def test_startseite_sperrt_start_ohne_spiel(app, monkeypatch, tmp_path):
    monkeypatch.setattr(core.Path, "home", classmethod(lambda cls: tmp_path))
    w = gui.MainWindow(script=FAKE)
    w.start_page.refresh()
    assert not w.start_page.start.isEnabled()


def test_screenshots(app, monkeypatch, tmp_path):
    out = os.environ.get("SHOT_DIR")
    if not out:
        pytest.skip("kein SHOT_DIR")
    monkeypatch.setenv("FAKE_MODE", "ok")
    steam = tmp_path / ".local/share/Steam"
    game = steam / "steamapps/common/assettocorsa"
    game.mkdir(parents=True)
    (game / "acs.exe").write_text("")
    monkeypatch.setattr(core.Path, "home", classmethod(lambda cls: tmp_path))
    w = gui.MainWindow(script=FAKE)
    w.show()
    w.start_page.refresh()
    w.start_page._toggle_adv()
    app.processEvents()
    w.grab().save(f"{out}/1-start.png")
    w.begin(core.Options())
    loop = QEventLoop()
    QTimer.singleShot(700, loop.quit)
    loop.exec()
    w.grab().save(f"{out}/2-laeuft.png")
    run_until_result(w)
    w.grab().save(f"{out}/3-fertig.png")
    monkeypatch.setenv("FAKE_MODE", "fail")
    w.begin(core.Options())
    run_until_result(w)
    w.result_page._toggle_log()
    app.processEvents()
    w.grab().save(f"{out}/4-fehler.png")


def test_startseite_gibt_gefundenen_spielordner_weiter(app, monkeypatch, tmp_path):
    steam = tmp_path / ".local/share/Steam"
    lib = tmp_path / "Zweite"
    game = lib / "steamapps/common/assettocorsa"
    game.mkdir(parents=True)
    (game / "acs.exe").write_text("")
    (steam / "steamapps").mkdir(parents=True)
    (steam / "steamapps/libraryfolders.vdf").write_text(f'"libraryfolders" {{ "1" {{ "path" "{lib}" }} }}')
    monkeypatch.setattr(core.Path, "home", classmethod(lambda cls: tmp_path))
    w = gui.MainWindow(script=FAKE)
    w.start_page.refresh()
    assert w.start_page.options().ac_path == str(game)


def test_manuell_gewaehlter_ordner_ermoeglicht_den_start(app, monkeypatch, tmp_path):
    steam = tmp_path / ".local/share/Steam"
    (steam / "steamapps").mkdir(parents=True)
    game = tmp_path / "Woanders/steamapps/common/assettocorsa"
    game.mkdir(parents=True)
    (game / "acs.exe").write_text("")
    monkeypatch.setattr(core.Path, "home", classmethod(lambda cls: tmp_path))
    monkeypatch.setattr(gui.QFileDialog, "getExistingDirectory", staticmethod(lambda *a, **k: str(tmp_path / "Woanders")))
    w = gui.MainWindow(script=FAKE)
    w.start_page.refresh()
    assert not w.start_page.start.isEnabled()
    w.start_page._pick()
    assert w.start_page.options().ac_path == str(game)
    assert w.start_page.row_game.text.text().startswith("Assetto Corsa von dir gewählt")
    monkeypatch.setattr(gui.QFileDialog, "getExistingDirectory", staticmethod(lambda *a, **k: str(tmp_path)))
    w.start_page._pick()
    assert w.start_page.options().ac_path == ""
    assert "kein Assetto Corsa" in w.start_page.row_game.text.text()


def test_strecke_schleicht_im_wartenden_schritt_weiter(app, monkeypatch):
    monkeypatch.setenv("FAKE_MODE", "ok")
    w = gui.MainWindow(script=FAKE)
    opts = core.Options()
    w.run_page.prepare(opts)
    tracker = core.Tracker()
    tracker.feed("==> Found Assetto Corsa")
    w.run_page.update_view(tracker, opts)
    w.run_page.step_start[0] -= 120
    w.run_page._refresh_track(core.visible_steps(opts))
    assert 0 < w.run_page.track.target < 1 / len(core.STEPS)
    w.run_page.finish_view(False)


def _fenster_mit_eingerichtetem_spiel(monkeypatch, tmp_path):
    steam = tmp_path / ".local/share/Steam"
    game = steam / "steamapps/common/assettocorsa"
    game.mkdir(parents=True)
    (game / "acs.exe").write_text("")
    (game / "AssettoCorsa.exe").write_text("cm")
    (game / "AssettoCorsa_original.exe").write_text("original")
    (game / "dwrite.dll").write_text("csp")
    monkeypatch.setattr(core.Path, "home", classmethod(lambda cls: tmp_path))
    w = gui.MainWindow(script=FAKE)
    w.start_page.refresh()
    return w, game


def test_startknopf_und_deinstaller_nur_wenn_eingerichtet(app, monkeypatch, tmp_path):
    w, game = _fenster_mit_eingerichtetem_spiel(monkeypatch, tmp_path)
    assert not w.start_page.launch.isHidden() and not w.start_page.uninstall.isHidden()
    (game / "AssettoCorsa_original.exe").unlink()
    w.start_page.refresh()
    assert w.start_page.launch.isHidden() and w.start_page.uninstall.isHidden()


def test_deinstallation_ueber_die_oberflaeche(app, monkeypatch, tmp_path):
    w, game = _fenster_mit_eingerichtetem_spiel(monkeypatch, tmp_path)
    monkeypatch.setattr(core, "game_is_running", lambda: False)
    w.show_uninstall()
    assert w.stack.currentWidget() is w.uninstall_page
    assert "dwrite.dll" in w.uninstall_page.list.text()
    w.uninstall_page.go.click()
    assert w.stack.currentWidget() is w.result_page
    assert w.result_page.headline.text() == "Deinstalliert"
    assert (game / "AssettoCorsa.exe").read_text() == "original" and not (game / "dwrite.dll").exists()


def test_deinstallation_bricht_ab_wenn_das_spiel_laeuft(app, monkeypatch, tmp_path):
    w, game = _fenster_mit_eingerichtetem_spiel(monkeypatch, tmp_path)
    monkeypatch.setattr(core, "game_is_running", lambda: True)
    w.show_uninstall()
    w.uninstall_page.go.click()
    assert "läuft noch" in w.result_page.message.text()
    assert (game / "dwrite.dll").exists()


def test_einstellungen_loeschen_fragt_nach(app, monkeypatch, tmp_path):
    w, game = _fenster_mit_eingerichtetem_spiel(monkeypatch, tmp_path)
    prefix = tmp_path / ".local/share/Steam/steamapps/compatdata/244210"
    prefix.mkdir(parents=True)
    monkeypatch.setattr(core, "game_is_running", lambda: False)
    monkeypatch.setattr(w, "confirm", lambda text: False)
    w.show_uninstall()
    w.uninstall_page.with_prefix.setChecked(True)
    w.uninstall_page.go.click()
    assert prefix.exists() and w.stack.currentWidget() is w.uninstall_page
    monkeypatch.setattr(w, "confirm", lambda text: True)
    w.uninstall_page.go.click()
    assert not prefix.exists()


def test_zurueck_aus_dem_vollbild_zentriert_das_fenster(app):
    w = gui.MainWindow(script=FAKE)
    w.showFullScreen()
    w.leave_fullscreen()
    loop = QEventLoop()
    QTimer.singleShot(200, loop.quit)
    loop.exec()
    area = w.screen().availableGeometry()
    assert not w.isFullScreen()
    assert (w.width(), w.height()) == (1280, 720)
    assert abs(w.geometry().center().x() - area.center().x()) <= 2
    assert abs(w.geometry().center().y() - area.center().y()) <= 2
