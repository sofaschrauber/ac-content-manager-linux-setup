"""Logik ohne Oberfläche: Schritte, Fehlertexte, Umgebung und Vorprüfung.

Die eigentliche Arbeit macht das unveränderte Skript in vendor/. Dieses Modul
liest nur seine Ausgabe mit und übersetzt sie in verständliche Worte.
"""
import math
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

VERSION = "1.5.2"
APP_ID = 244210
DEFAULT_PROTON = "GE-Proton11-7"
PROTON_CHOICES = ["GE-Proton11-7", "GE-Proton9-20"]
REQUIRED_TOOLS = ["curl", "tar", "unzip", "python3", "sha512sum", "pgrep"]

_ANSI = re.compile(r"\x1b\[[0-9;]*m")
_PERCENT = re.compile(r"(\d{1,3}(?:\.\d)?)%")

# (Titel, Hinweis, Muster der Skript-Zeile nach "==>")
STEPS = [
    ("Spiel in Steam finden", "", r"^Found Assetto Corsa"),
    ("Proton für Assetto Corsa einrichten",
     "Proton ist die Brücke, mit der Windows-Spiele unter Linux laufen.",
     r"^(Installing GE-Proton|Telling Steam to run|Steam already runs)"),
    ("Content Manager installieren", "", r"^Content Manager$"),
    ("Grafik-Erweiterung CSP installieren", "", r"^Custom Shaders Patch$"),
    ("Content Manager einstellen", "", r"^Configuring Content Manager"),
    ("Windows-Umgebung vorbereiten",
     "Das dauert mehrere Minuten und zeigt zwischendurch nichts an. "
     "Es kann sich kurz ein Fenster öffnen und wieder schließen. Das ist normal.",
     r"^(Starting Assetto Corsa once|Wine prefix is already set up|Rebuilding the Wine prefix)"),
    ("Schriften einrichten", "Das dauert eine Weile.",
     r"^(Installing the fonts|Giving Content Manager|Turning on font smoothing)"),
    ("Startmenü-Eintrag anlegen", "", r"^Desktop entry"),
]
CSP_STEP = 3

# (Muster der Skript-Fehlermeldung, Text für den Nutzer)
_ERRORS = [
    (r"Assetto Corsa is not installed",
     "Assetto Corsa ist in Steam nicht installiert. Installiere das Spiel zuerst in Steam "
     "und starte dieses Programm danach noch einmal."),
    (r"Steam is not installed",
     "Steam wurde nicht gefunden. Installiere Steam und das Spiel zuerst "
     "und starte dieses Programm danach noch einmal."),
    (r"is incomplete; let Steam finish",
     "Steam lädt Assetto Corsa noch herunter. Warte, bis die Installation fertig ist, "
     "und versuche es dann noch einmal."),
    (r"Steam did not close",
     "Steam ließ sich nicht schließen. Beende Steam selbst (Rechtsklick auf das Steam-Symbol, "
     "dann Beenden) und versuche es noch einmal."),
    (r"Assetto Corsa or Content Manager is running",
     "Assetto Corsa oder der Content Manager läuft noch. Beende beide und versuche es noch einmal."),
    (r"Steam has never been started",
     "Steam wurde noch nie gestartet. Starte Steam einmal, melde dich an, "
     "beende es wieder und versuche es dann noch einmal."),
    (r"download failed|is corrupt|could not be downloaded|could not look up|cannot find GE-Proton",
     "Ein Download hat nicht geklappt. Prüfe die Internetverbindung und versuche es noch einmal."),
    (r"gave up after|stopped before its launcher came up|Proton did not create the Wine prefix",
     "Das Spiel hat sich beim ersten Start nicht geöffnet. Starte Assetto Corsa einmal selbst "
     "in Steam, schließe es wieder und versuche es dann noch einmal."),
    (r"(\w+) is not installed",
     "Auf deinem System fehlt ein Hilfsprogramm. Installiere es über die Software-Verwaltung "
     "deiner Distribution und versuche es noch einmal."),
]

_WARNINGS = [
    (r"protontricks is not installed",
     "Das Programm „protontricks“ fehlt. Deshalb wurden Schriften übersprungen und der Content "
     "Manager sieht evtl. schlecht aus. Installiere „protontricks“ über die Software-Verwaltung "
     "und starte die Einrichtung noch einmal."),
    (r"Windows filesystem",
     "Das Spiel liegt auf einer Windows-Festplatte (NTFS). Das ist unter Linux unzuverlässig. "
     "Besser ist eine Linux-Festplatte (ext4 oder btrfs)."),
]


def translate_error(message):
    for pattern, text in _ERRORS:
        if re.search(pattern, message):
            return text
    return "Es ist ein unerwarteter Fehler aufgetreten. Unter „Details“ steht, was genau passiert ist."


def translate_warning(message):
    for pattern, text in _WARNINGS:
        if re.search(pattern, message):
            return text
    return None


@dataclass
class Options:
    proton: str = DEFAULT_PROTON
    install_csp: bool = True
    fresh: bool = False
    ac_path: str = ""


def build_args(opts):
    """Optionen für das Skript. Alles Zusätzliche (Pure, HUD ...) bleibt aus."""
    args = ["--no-pure", "--no-hud", "--no-lfm", "--no-coach", "--no-moza-telemetry",
            "--proton", opts.proton]
    if not opts.install_csp:
        args.append("--no-csp")
    if opts.fresh:
        args.append("--fresh")
    if opts.ac_path:
        # Das Skript nimmt sonst den ersten Ordner "assettocorsa", auch einen leeren Rest-Ordner.
        args += ["--ac-path", str(opts.ac_path)]
    return args


def visible_steps(opts):
    """Indizes der Schritte, die in der Liste erscheinen."""
    return [i for i in range(len(STEPS)) if opts.install_csp or i != CSP_STEP]


class Tracker:
    """Liest die Ausgabe des Skripts Zeile für Zeile mit."""

    def __init__(self):
        self.current = None
        self.done = set()
        self.error = None
        self.error_raw = None
        self.warnings = []
        self.detail = ""
        self.percent = None

    def _match_step(self, text):
        for i, (_, _, pattern) in enumerate(STEPS):
            if re.search(pattern, text):
                return i
        return None

    def feed(self, raw):
        line = _ANSI.sub("", raw).strip()
        if not line:
            return
        if line.startswith("==>"):
            idx = self._match_step(line[3:].strip())
            self.percent = None
            self.detail = ""
            if idx is not None and idx != self.current:
                if self.current is not None:
                    self.done.add(self.current)
                self.done.discard(idx)
                self.current = idx
        elif line.startswith("error:"):
            message = line[6:].strip()
            if message.startswith("command failed at line"):
                if self.error is None:
                    self.error_raw = message
                return
            self.error_raw = message
            self.error = translate_error(message)
        elif line.startswith("warning:"):
            text = translate_warning(line[8:].strip())
            if text and text not in self.warnings:
                self.warnings.append(text)
        else:
            match = _PERCENT.search(line)
            if match and "#" in line:
                self.percent = float(match.group(1))
            else:
                self.detail = line

    def finish(self, ok):
        if ok:
            if self.current is not None:
                self.done.add(self.current)
            self.done.update(range(len(STEPS)))
        elif self.error is None:
            self.error = translate_error(self.error_raw or "")

    def fraction(self, opts):
        shown = visible_steps(opts)
        count = len([i for i in shown if i in self.done])
        return count / len(shown)


def clean_env(env):
    """Umgebung für das Skript ohne Reste des AppImage, damit curl, python3 und
    protontricks die Systemversionen benutzen."""
    out = dict(env)
    appdir = out.get("APPDIR", "")
    for key in ("PYTHONHOME", "PYTHONPATH", "QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH",
                "QML2_IMPORT_PATH", "APPDIR", "APPIMAGE", "ARGV0", "OWD"):
        out.pop(key, None)
    for key in ("PATH", "LD_LIBRARY_PATH"):
        if key in out:
            parts = [p for p in out[key].split(":") if p and not (appdir and p.startswith(appdir))]
            if parts:
                out[key] = ":".join(parts)
            else:
                out.pop(key)
    out["NO_COLOR"] = "1"
    return out


# ---- Vorprüfung (nur Anzeige, die Arbeit macht das Skript) ----

@dataclass
class Preflight:
    steam_dir: Path = None
    steam_kind: str = ""
    game_dir: Path = None
    missing_tools: list = field(default_factory=list)
    has_protontricks: bool = False

    @property
    def can_start(self):
        return self.steam_dir is not None and self.game_dir is not None and not self.missing_tools


def _steam_candidates(home):
    return [
        (home / ".local/share/Steam", "Steam"),
        (home / ".steam/root", "Steam"),
        (home / ".var/app/com.valvesoftware.Steam/data/Steam", "Steam (Flatpak)"),
        (home / "snap/steam/common/.local/share/Steam", "Steam (Snap)"),
    ]


def _library_paths(steam_dir):
    paths = [steam_dir]
    vdf = steam_dir / "steamapps/libraryfolders.vdf"
    try:
        text = vdf.read_text(errors="ignore")
    except OSError:
        return paths
    for match in re.finditer(r'"path"\s+"([^"]+)"', text):
        paths.append(Path(match.group(1).replace("\\\\", "\\")))
    return paths


def resolve_game_dir(chosen):
    """Macht aus einem vom Nutzer gewählten Ordner den Spielordner oder gibt None zurück.
    Erlaubt sind der Spielordner selbst, "common", "steamapps" oder die Bibliothek."""
    base = Path(chosen)
    for sub in ("", "assettocorsa", "common/assettocorsa", "steamapps/common/assettocorsa"):
        game = base / sub if sub else base
        if game.name == "assettocorsa" and (game / "acs.exe").exists():
            return game
    return None


def run_preflight(home=None, path_env=None):
    home = Path(home) if home else Path.home()
    result = Preflight()
    for steam_dir, kind in _steam_candidates(home):
        if (steam_dir / "steamapps").is_dir() or (steam_dir / "config").is_dir():
            if result.steam_dir is None:
                result.steam_dir, result.steam_kind = steam_dir.resolve(), kind
            for lib in _library_paths(steam_dir):
                game = lib / "steamapps/common/assettocorsa"
                if (game / "acs.exe").exists():
                    result.steam_dir, result.steam_kind = steam_dir.resolve(), kind
                    result.game_dir = game
                    break
        if result.game_dir:
            break
    result.missing_tools = [t for t in REQUIRED_TOOLS if not shutil.which(t, path=path_env)]
    result.has_protontricks = bool(shutil.which("protontricks", path=path_env))
    return result


# ---- Anzeige "Arbeitet gerade" und Streckenfortschritt ----

# (Programmname, Text). Die Reihenfolge entscheidet, welcher Text gewinnt.
_ACTIVITY = [
    (("winetricks", "protontricks"), "protontricks installiert Schriften"),
    (("curl", "wget"), "Eine Datei wird heruntergeladen"),
    (("unzip", "tar", "7z"), "Dateien werden entpackt"),
    (("wineserver", "wine", "wine64"), "Die Windows-Umgebung (Wine) arbeitet"),
]


def describe_activity(names):
    """Text für das, was gerade läuft, aus Programmnamen. None, wenn nichts Bekanntes läuft."""
    names = set(names)
    for keys, text in _ACTIVITY:
        if names.intersection(keys):
            return text
    return None


def running_names(pgid):
    """Namen der Programme in der Prozessgruppe des Skripts, plus ein laufender wineserver."""
    names = []
    for args in (["pgrep", "-g", str(pgid), "-l"], ["pgrep", "-x", "-l", "wineserver"]):
        try:
            out = subprocess.run(args, capture_output=True, text=True, timeout=2).stdout
        except (OSError, subprocess.SubprocessError):
            continue
        names += [line.split(None, 1)[1].strip() for line in out.splitlines() if " " in line.strip()]
    return names


def creep_fraction(done_fraction, step_count, seconds_in_step, tau=60.0):
    """Streckenfortschritt. Meldet das Skript nichts, fährt das Auto im laufenden Schritt langsam
    weiter, erreicht das Ende des Schritts aber nie von selbst. Kein echter Prozentwert."""
    slot = 1.0 / max(step_count, 1)
    return min(1.0, done_fraction + slot * 0.9 * (1 - math.exp(-max(seconds_in_step, 0) / tau)))


# ---- Hintergrund, Spielstart, Deinstallation ----

def background_path():
    """Eigenes Bild in ~/.config/ac-content-manager-linux-setup/hintergrund.jpg hat Vorrang vor dem mitgelieferten."""
    own = Path.home() / ".config/ac-content-manager-linux-setup/hintergrund.jpg"
    return own if own.is_file() else Path(__file__).parent / "assets" / "hintergrund.jpg"


STEAM_START_URL = f"steam://rungameid/{APP_ID}"
DESKTOP_ENTRY = ".local/share/applications/Assetto Corsa.desktop"
ORIGINAL_EXE = "AssettoCorsa_original.exe"


def is_set_up(game_dir):
    """Das Skript legt das Original-Startprogramm als AssettoCorsa_original.exe ab."""
    return bool(game_dir) and (Path(game_dir) / ORIGINAL_EXE).is_file()


@dataclass
class UninstallPlan:
    restore_exe: bool = False          # Original-Startprogramm zurückholen
    remove: list = field(default_factory=list)   # Dateien und Ordner, die weg sollen
    prefix: list = field(default_factory=list)   # Windows-Umgebung (nur auf Wunsch)

    def lines(self, with_prefix):
        out = []
        if self.restore_exe:
            out.append("Das Original-Startprogramm des Spiels wird zurückgeholt (der Content Manager wird entfernt)")
        for path in self.remove:
            out.append(f"{path.name}" + (" (Ordner)" if path.is_dir() else ""))
        if with_prefix:
            out += [f"{path} (Windows-Umgebung mit deinen Einstellungen)" for path in self.prefix]
        return out


def plan_uninstall(game_dir, home=None):
    game, home = Path(game_dir), Path(home) if home else Path.home()
    plan = UninstallPlan(restore_exe=(game / ORIGINAL_EXE).is_file())
    # CSP legt diese beiden Dinge im Spielordner ab. Eigene Autos, Strecken und Mods bleiben unberührt.
    for name in ("dwrite.dll", "extension"):
        if (game / name).exists():
            plan.remove.append(game / name)
    entry = home / DESKTOP_ENTRY
    if entry.exists():
        plan.remove.append(entry)
    steamapps = game.parent.parent
    if steamapps.name == "steamapps":
        for name in (str(APP_ID), f"{APP_ID}.assetto-corsa-setup"):
            path = steamapps / "compatdata" / name
            if path.exists():
                plan.prefix.append(path)
    return plan


def game_is_running():
    for pattern in (r"\\acs(_x86)?\.exe", r"^[A-Za-z]:\\.*\\AssettoCorsa\.exe"):
        try:
            if subprocess.run(["pgrep", "-f", pattern], capture_output=True, timeout=2).returncode == 0:
                return True
        except (OSError, subprocess.SubprocessError):
            pass
    return False


def run_uninstall(game_dir, plan, with_prefix):
    """Führt den Plan aus. Gibt (erledigt, Fehler) als Listen von Texten zurück."""
    game = Path(game_dir)
    done, errors = [], []
    if plan.restore_exe:
        try:
            os.replace(game / ORIGINAL_EXE, game / "AssettoCorsa.exe")
            done.append("Original-Startprogramm zurückgeholt")
        except OSError as e:
            errors.append(f"Das Original-Startprogramm ließ sich nicht zurückholen: {e}")
    targets = list(plan.remove) + (list(plan.prefix) if with_prefix else [])
    for path in targets:
        try:
            if path.is_dir() and not path.is_symlink():
                shutil.rmtree(path)
            else:
                path.unlink()
            done.append(f"{path.name} entfernt")
        except FileNotFoundError:
            pass
        except OSError as e:
            errors.append(f"{path.name} ließ sich nicht entfernen: {e}")
    if shutil.which("update-desktop-database"):
        try:
            subprocess.run(["update-desktop-database", str(Path.home() / ".local/share/applications")],
                           capture_output=True, timeout=10)
        except (OSError, subprocess.SubprocessError):
            pass
    return done, errors
