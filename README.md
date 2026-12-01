# Assetto Corsa Content Manager für Linux einrichten, Version 1.5.1

Deutsch · [English](README.en.md)

Ein Programm für Linux, das den Content Manager für Assetto Corsa (Steam) einrichtet, mit Proton und der Grafik-Erweiterung CSP. Du drückst einen Knopf, mehr musst du nicht tun.

![Startseite](bilder/start.png)

## Benutzen

1. Assetto Corsa in Steam installieren und Steam einmal starten.
2. Die Datei `Assetto-Corsa-Content-Manager-einrichten-1.5.1-x86_64.AppImage` unter Releases herunterladen. Rechtsklick, Eigenschaften, Zugriffsrechte: „Ausführbar“ erlauben. Dann doppelt anklicken.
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

Die Arbeit macht das Skript `assetto-corsa-setup` von crmne. Es liegt unverändert in `ac_einrichten/vendor/`. Die Oberfläche startet es und zeigt seine Schritte in einfachen Worten.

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
