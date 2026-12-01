# Assetto Corsa Content Manager für Linux einrichten, Version 1.5.2

Deutsch · [English](#english)

Ein Programm für Linux, das den Content Manager für Assetto Corsa (Steam) einrichtet, mit Proton und der Grafik-Erweiterung CSP. Du drückst einen Knopf, mehr musst du nicht tun.

![Startseite](bilder/start.png)

## Benutzen

1. Assetto Corsa in Steam installieren und Steam einmal starten.
2. Die Datei `Assetto-Corsa-Content-Manager-einrichten-1.5.2-x86_64.AppImage` unter Releases herunterladen. Rechtsklick, Eigenschaften, Zugriffsrechte: „Ausführbar“ erlauben. Dann doppelt anklicken.
3. „Jetzt einrichten“ drücken. Steam wird kurz geschlossen. Der erste Start des Spiels dauert mehrere Minuten und zeigt zwischendurch nichts an. Das ist normal.
4. Danach Assetto Corsa in Steam starten. Der Content Manager öffnet sich.

![Einrichtung läuft](bilder/laeuft.png)

![Fertig](bilder/fertig.png)

Ist alles eingerichtet, gibt es „Assetto Corsa starten“ und „Deinstallieren“. Beim Deinstallieren kommt das Original-Startprogramm zurück. Spiel, Autos, Strecken und Mods bleiben.

Das Programm startet im Vollbild. Mit F11 oder Esc wechselst du ins Fenster.

## Gut zu wissen

- Das Spiel gehört auf eine Linux-Festplatte (ext4 oder btrfs), nicht auf NTFS.
- Für schöne Schriften im Content Manager braucht es das Programm `protontricks`. Fehlt es, zeigt dir das Programm einen Hinweis. Installiere es dann über die Software-Verwaltung deiner Distribution.
- Startet das Fenster nicht, fehlt auf manchen Systemen die Bibliothek `libxcb-cursor0` (Fedora und Nobara: `libxcb-cursor`).
- Startet das Spiel nicht, probiere unter „Erweitert“ die Proton-Version `GE-Proton9-20`. Voreingestellt ist `GE-Proton11-7`.
- Mit dem echten Spiel ist das Programm noch nicht getestet. Getestet sind nur die Oberfläche und die Auswertung mit einem Test-Skript.

## Was im Hintergrund passiert

Die Arbeit macht das Skript `assetto-corsa-setup` von crmne. Es liegt unverändert in `ac_content_manager_setup/vendor/`. Die Oberfläche startet es und zeigt seine Schritte in einfachen Worten.

Das Skript findet Steam und das Spiel, lädt GE-Proton, setzt den Content Manager anstelle des Original-Startprogramms ein, installiert den Custom Shaders Patch und startet das Spiel einmal, damit die Windows-Umgebung entsteht.

Nicht enthalten sind Content Manager, Custom Shaders Patch, GE-Proton und die Selawik-Schrift. Das Skript lädt sie von ihren Webseiten. Sie haben eigene Lizenzen.

## Selbst bauen

```
python3 -m pytest tests          # Tests
bash build/baue-appimage.sh      # AppImage (braucht uv und Internet)
```

Auf GitHub baut `.github/workflows/appimage.yml` das AppImage bei jedem Tag `v…` oder per Knopf.

## Herkunft und Lizenz

Dieses Programm steht unter der GPL-2.0 (Datei `LICENSE`), weil es das Skript von crmne enthält:

- `assetto-corsa-setup` von crmne, <https://github.com/crmne/assetto-corsa-setup> (GPL-2.0)
- Es baut auf `assettocorsa-linux-setup` von sihawido auf, <https://github.com/sihawido/assettocorsa-linux-setup> (GPL-2.0).
- Ideen für die Prüfliste kommen aus <https://github.com/datboip/assetto-corsa-csp-linux>.

---

<a id="english"></a>

# Assetto Corsa Content Manager Setup for Linux, version 1.5.2

[Deutsch](#assetto-corsa-content-manager-für-linux-einrichten-version-152) · English

A Linux program that sets up the Content Manager for Assetto Corsa (Steam), including Proton and the CSP graphics extension. You press one button, nothing more to do. The program's interface is in German.

![Start page](bilder/start.png)

## How to use

1. Install Assetto Corsa in Steam and start Steam once.
2. Download `Assetto-Corsa-Content-Manager-einrichten-1.5.2-x86_64.AppImage` from Releases. Right-click, Properties, Permissions: allow "Executable". Then double-click it.
3. Press "Jetzt einrichten" (Set up now). Steam is closed briefly. The first start of the game takes several minutes and shows nothing in between. That is normal.
4. Then start Assetto Corsa in Steam. The Content Manager opens.

![Setup running](bilder/laeuft.png)

![Done](bilder/fertig.png)

Once everything is set up, there are "Assetto Corsa starten" (start the game) and "Deinstallieren" (uninstall). Uninstalling restores the original launcher. Game, cars, tracks and mods stay.

The program starts in full screen. Press F11 or Esc to switch to a window.

## Good to know

- The game belongs on a Linux drive (ext4 or btrfs), not on NTFS.
- For nice fonts in the Content Manager you need the program `protontricks`. If it is missing, the program shows a hint. Install it through your distribution's software manager.
- If the window does not start, some systems lack the library `libxcb-cursor0` (Fedora and Nobara: `libxcb-cursor`).
- If the game does not start, try the Proton version `GE-Proton9-20` under "Erweitert" (Advanced). The default is `GE-Proton11-7`.
- The program has not yet been tested with the real game. Only the interface and the script output parsing were tested, using a test script.

## What happens behind the scenes

The work is done by the script `assetto-corsa-setup` by crmne. It is included unchanged in `ac_content_manager_setup/vendor/`. The interface starts it and shows its steps in plain words.

The script finds Steam and the game, downloads GE-Proton, puts the Content Manager in place of the original launcher, installs Custom Shaders Patch and starts the game once so that the Windows environment gets built.

Not included are the Content Manager, Custom Shaders Patch, GE-Proton and the Selawik font. The script downloads them from their websites. They have their own licenses.

## Build it yourself

```
python3 -m pytest tests          # tests
bash build/baue-appimage.sh      # AppImage (needs uv and internet)
```

On GitHub, `.github/workflows/appimage.yml` builds the AppImage for every tag `v…` or on a button press.

## Origin and license

This program is licensed under GPL-2.0 (file `LICENSE`) because it contains the script by crmne:

- `assetto-corsa-setup` by crmne, <https://github.com/crmne/assetto-corsa-setup> (GPL-2.0)
- It builds on `assettocorsa-linux-setup` by sihawido, <https://github.com/sihawido/assettocorsa-linux-setup> (GPL-2.0).
- Ideas for the checklist come from <https://github.com/datboip/assetto-corsa-csp-linux>.
