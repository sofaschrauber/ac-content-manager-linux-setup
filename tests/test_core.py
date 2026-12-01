import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ac_content_manager_setup import core  # noqa: E402

SCRIPT = Path(__file__).resolve().parent.parent / "ac_content_manager_setup" / "vendor" / "assetto-corsa-setup"


def feed_all(lines):
    t = core.Tracker()
    for line in lines:
        t.feed(line)
    return t


def test_schritte_laufen_der_reihe_nach():
    t = feed_all(["==> Found Assetto Corsa", "    pfad", "==> Installing GE-Proton11-7",
                  "==> Telling Steam to run Assetto Corsa with GE-Proton11-7", "==> Content Manager"])
    assert t.current == 2
    assert t.done == {0, 1}


def test_proton_schritte_sind_ein_schritt():
    t = feed_all(["==> Steam already runs Assetto Corsa with GE-Proton11-7"])
    assert t.current == 1


def test_unbekannter_schritt_wird_ignoriert():
    t = feed_all(["==> Found Assetto Corsa", "==> Something else entirely"])
    assert t.current == 0 and t.done == set()


def test_download_prozent_wird_gelesen():
    t = feed_all(["==> Installing GE-Proton11-7", "######      41.5%"])
    assert t.percent == 41.5


def test_prozent_wird_beim_naechsten_schritt_geloescht():
    t = feed_all(["######  41.5%", "==> Content Manager"])
    assert t.percent is None


def test_ansi_farben_werden_entfernt():
    t = feed_all(["\x1b[1m==>\x1b[0m Found Assetto Corsa"])
    assert t.current == 0


@pytest.mark.parametrize("zeile,stichwort", [
    ("error: Assetto Corsa is not installed. Install it in Steam first, or pass --ac-path.", "in Steam nicht installiert"),
    ("error: Steam did not close; quit it and run this again", "Steam ließ sich nicht schließen"),
    ("error: Assetto Corsa or Content Manager is running; close it and run this again", "läuft noch"),
    ("error: download failed: https://x", "Internetverbindung"),
    ("error: gave up after 30 minutes waiting for Assetto Corsa to start", "nicht geöffnet"),
    ("error: Steam has never been started; start it once and log in", "noch nie gestartet"),
    ("error: unzip is not installed", "Hilfsprogramm"),
    ("error: something weird", "unerwarteter Fehler"),
])
def test_fehlertexte(zeile, stichwort):
    t = feed_all([zeile])
    assert stichwort in t.error


def test_spielstand_unvollstaendig_hat_vorrang_vor_allgemeinem_text():
    t = feed_all(["error: Assetto Corsa in '/x' is incomplete; let Steam finish installing it"])
    assert "lädt Assetto Corsa noch herunter" in t.error


def test_command_failed_zeile_ueberschreibt_den_fehler_nicht():
    t = feed_all(["error: download failed: x", "error: command failed at line 9: false"])
    assert "Internetverbindung" in t.error


def test_nur_command_failed_ergibt_trotzdem_eine_meldung():
    t = feed_all(["error: command failed at line 9: false"])
    t.finish(False)
    assert t.error


def test_warnung_protontricks():
    t = feed_all(["warning: protontricks is not installed; skipping Content Manager's interface font"])
    assert "protontricks" in t.warnings[0]


def test_warnung_wird_nicht_doppelt_gezeigt():
    line = "warning: protontricks is not installed; skipping x"
    assert len(feed_all([line, line]).warnings) == 1


def test_finish_ok_setzt_alles_auf_fertig():
    t = feed_all(["==> Found Assetto Corsa"])
    t.finish(True)
    assert t.fraction(core.Options()) == 1.0


def test_fortschritt_ohne_csp_zaehlt_den_csp_schritt_nicht():
    opts = core.Options(install_csp=False)
    assert core.CSP_STEP not in core.visible_steps(opts)
    t = core.Tracker()
    t.finish(True)
    assert t.fraction(opts) == 1.0


def test_optionen_standard():
    args = core.build_args(core.Options())
    assert args[-2:] == ["--proton", "GE-Proton11-7"]
    assert "--no-csp" not in args and "--fresh" not in args
    for flag in ("--no-pure", "--no-hud", "--no-lfm", "--no-coach", "--no-moza-telemetry"):
        assert flag in args


def test_optionen_ohne_csp_und_neu_aufbauen():
    args = core.build_args(core.Options(proton="GE-Proton9-20", install_csp=False, fresh=True))
    assert "--no-csp" in args and "--fresh" in args and "GE-Proton9-20" in args


def test_alle_flags_kennt_das_echte_skript():
    text = SCRIPT.read_text()
    for flag in core.build_args(core.Options(install_csp=False, fresh=True)):
        if flag.startswith("--"):
            assert f"{flag})" in text or f"{flag}|" in text, flag


def test_alle_schritt_muster_kommen_im_echten_skript_vor():
    text = SCRIPT.read_text()
    for needle in ["step \"Found Assetto Corsa\"", "step \"Installing $1\"", "step \"Content Manager\"",
                   "step \"Custom Shaders Patch\"", "step \"Configuring Content Manager\"",
                   "Starting Assetto Corsa once", "Wine prefix is already set up", "Desktop entry",
                   "Giving Content Manager a proper interface font", "Telling Steam to run"]:
        assert needle in text, needle


def test_umgebung_ohne_appimage_reste():
    env = {"APPDIR": "/tmp/.mount_x", "PYTHONHOME": "/tmp/.mount_x/usr", "PYTHONPATH": "/tmp/.mount_x/lib",
           "PATH": "/tmp/.mount_x/usr/bin:/usr/bin:/bin", "LD_LIBRARY_PATH": "/tmp/.mount_x/usr/lib",
           "HOME": "/home/k", "QT_PLUGIN_PATH": "/tmp/.mount_x/plugins"}
    out = core.clean_env(env)
    assert out["PATH"] == "/usr/bin:/bin"
    assert "LD_LIBRARY_PATH" not in out and "PYTHONHOME" not in out and "QT_PLUGIN_PATH" not in out
    assert out["HOME"] == "/home/k" and out["NO_COLOR"] == "1"


def test_umgebung_ohne_appimage_bleibt_unveraendert():
    out = core.clean_env({"PATH": "/usr/bin", "HOME": "/h"})
    assert out["PATH"] == "/usr/bin"


def test_vorpruefung_findet_spiel_in_zweiter_bibliothek(tmp_path):
    steam = tmp_path / ".local/share/Steam"
    (steam / "steamapps").mkdir(parents=True)
    lib = tmp_path / "Spiele"
    game = lib / "steamapps/common/assettocorsa"
    game.mkdir(parents=True)
    (game / "acs.exe").write_text("")
    (steam / "steamapps/libraryfolders.vdf").write_text(f'"libraryfolders" {{ "1" {{ "path" "{lib}" }} }}')
    pre = core.run_preflight(home=tmp_path)
    assert pre.steam_dir is not None and pre.game_dir == game


def test_vorpruefung_ohne_steam(tmp_path):
    pre = core.run_preflight(home=tmp_path)
    assert pre.steam_dir is None and pre.game_dir is None and not pre.can_start


def test_vorpruefung_findet_flatpak_steam(tmp_path):
    steam = tmp_path / ".var/app/com.valvesoftware.Steam/data/Steam"
    game = steam / "steamapps/common/assettocorsa"
    game.mkdir(parents=True)
    (game / "acs.exe").write_text("")
    pre = core.run_preflight(home=tmp_path)
    assert pre.steam_kind == "Steam (Flatpak)" and pre.game_dir == game


def test_ac_path_wird_an_das_skript_gegeben():
    args = core.build_args(core.Options(ac_path="/mnt/x/SteamLibrary/steamapps/common/assettocorsa"))
    assert args[args.index("--ac-path") + 1] == "/mnt/x/SteamLibrary/steamapps/common/assettocorsa"
    assert "--ac-path" not in core.build_args(core.Options())


def test_vorpruefung_ueberspringt_leeren_rest_ordner(tmp_path):
    steam = tmp_path / ".local/share/Steam"
    stub = steam / "steamapps/common/assettocorsa"
    stub.mkdir(parents=True)
    (stub / "AssettoCorsa.exe").write_text("")  # Rest eines alten Versuchs, ohne acs.exe
    lib = tmp_path / "Zweite"
    game = lib / "steamapps/common/assettocorsa"
    game.mkdir(parents=True)
    (game / "acs.exe").write_text("")
    (steam / "steamapps/libraryfolders.vdf").write_text(f'"libraryfolders" {{ "1" {{ "path" "{lib}" }} }}')
    assert core.run_preflight(home=tmp_path).game_dir == game


def test_gewaehlter_ordner_wird_aufgeloest(tmp_path):
    game = tmp_path / "Lib/steamapps/common/assettocorsa"
    game.mkdir(parents=True)
    (game / "acs.exe").write_text("")
    for chosen in (game, game.parent, game.parent.parent, tmp_path / "Lib"):
        assert core.resolve_game_dir(chosen) == game


def test_falscher_ordner_wird_abgelehnt(tmp_path):
    (tmp_path / "irgendwas").mkdir()
    assert core.resolve_game_dir(tmp_path / "irgendwas") is None
    leer = tmp_path / "assettocorsa"
    leer.mkdir()
    assert core.resolve_game_dir(leer) is None


def test_aktivitaet_wird_erkannt():
    assert "protontricks" in core.describe_activity(["bash", "winetricks"])
    assert "heruntergeladen" in core.describe_activity(["curl"])
    assert core.describe_activity(["bash", "sleep"]) is None


def test_strecke_schleicht_aber_erreicht_das_ende_nicht():
    assert core.creep_fraction(0.5, 8, 0) == 0.5
    langsam = core.creep_fraction(0.5, 8, 600)
    assert 0.5 < langsam < 0.5 + 1 / 8
    assert core.creep_fraction(1.0, 8, 600) == 1.0


def _eingerichtetes_spiel(tmp_path):
    steamapps = tmp_path / "Lib/steamapps"
    game = steamapps / "common/assettocorsa"
    (game / "extension/config").mkdir(parents=True)
    (game / "content/cars").mkdir(parents=True)
    (game / "content/cars/mein_auto.txt").write_text("bleibt")
    (game / "acs.exe").write_text("")
    (game / "AssettoCorsa.exe").write_text("content-manager")
    (game / "AssettoCorsa_original.exe").write_text("original")
    (game / "dwrite.dll").write_text("csp")
    (steamapps / "compatdata/244210").mkdir(parents=True)
    (steamapps / "compatdata/244210/pfx.txt").write_text("einstellungen")
    (steamapps / "compatdata/244210.assetto-corsa-setup").mkdir()
    home = tmp_path / "home"
    (home / ".local/share/applications").mkdir(parents=True)
    (home / core.DESKTOP_ENTRY).write_text("[Desktop Entry]")
    return game, steamapps, home


def test_ist_eingerichtet_erkennt_das_original(tmp_path):
    game, _, _ = _eingerichtetes_spiel(tmp_path)
    assert core.is_set_up(game)
    (game / "AssettoCorsa_original.exe").unlink()
    assert not core.is_set_up(game)
    assert not core.is_set_up(None)


def test_deinstallation_ohne_einstellungen(tmp_path):
    game, steamapps, home = _eingerichtetes_spiel(tmp_path)
    plan = core.plan_uninstall(game, home=home)
    done, errors = core.run_uninstall(game, plan, with_prefix=False)
    assert not errors
    assert (game / "AssettoCorsa.exe").read_text() == "original"
    assert not (game / "AssettoCorsa_original.exe").exists()
    assert not (game / "dwrite.dll").exists() and not (game / "extension").exists()
    assert (game / "content/cars/mein_auto.txt").read_text() == "bleibt"   # eigene Inhalte bleiben
    assert (game / "acs.exe").exists()
    assert (steamapps / "compatdata/244210/pfx.txt").exists()               # Einstellungen bleiben


def test_deinstallation_mit_einstellungen(tmp_path):
    game, steamapps, home = _eingerichtetes_spiel(tmp_path)
    plan = core.plan_uninstall(game, home=home)
    assert len(plan.prefix) == 2
    core.run_uninstall(game, plan, with_prefix=True)
    assert not (steamapps / "compatdata/244210").exists()
    assert not (steamapps / "compatdata/244210.assetto-corsa-setup").exists()
    assert (steamapps / "compatdata").is_dir()


def test_plan_fasst_nichts_ausserhalb_an(tmp_path):
    game = tmp_path / "irgendwo/assettocorsa"
    game.mkdir(parents=True)
    plan = core.plan_uninstall(game, home=tmp_path / "h")
    assert not plan.restore_exe and plan.remove == [] and plan.prefix == []


def test_hintergrund_eigenes_bild_hat_vorrang(tmp_path, monkeypatch):
    monkeypatch.setattr(core.Path, "home", classmethod(lambda cls: tmp_path))
    assert core.background_path().name == "hintergrund.jpg" and "assets" in str(core.background_path())
    own = tmp_path / ".config/ac-content-manager-linux-setup"
    own.mkdir(parents=True)
    (own / "hintergrund.jpg").write_text("x")
    assert core.background_path() == own / "hintergrund.jpg"
