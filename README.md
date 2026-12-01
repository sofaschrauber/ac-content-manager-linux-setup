# Assetto Corsa einrichten – Version 1.5.0

Ein Programm mit grafischer Oberfläche, das Assetto Corsa (Steam) unter Linux mit dem Content Manager
einrichtet. Ein Klick, keine Kommandozeile.

## Benutzen

1. Assetto Corsa in Steam installieren und Steam einmal starten.
2. Die Datei `Assetto-Corsa-einrichten-1.5.0-x86_64.AppImage` herunterladen, mit Rechtsklick
   (Eigenschaften, Zugriffsrechte) „Ausführbar“ erlauben und doppelt anklicken.
3. „Jetzt einrichten“ drücken. Steam wird kurz geschlossen. Der erste Start des Spiels dauert
   mehrere Minuten und zeigt zwischendurch nichts an. Das ist normal.
4. Danach Assetto Corsa in Steam starten. Es öffnet sich der Content Manager.

Ohne AppImage: Doppelklick auf `Assetto-Corsa-einrichten.desktop` im Programmordner (KDE fragt beim ersten Mal nach
Vertrauen, dann „Ausführbar“ erlauben). Oder `./start.sh`. Beides braucht Python 3 und PySide6 auf dem System.
Ohne zusätzliche Programme läuft nur das AppImage.

Das Programm startet im Vollbild (F11 oder Esc wechselt ins Fenster). Das Fenster hat keinen Rahmen:
Verschieben an freier Fläche, Minimieren, Vollbild und Schließen oben rechts, Größe ändern an der Ecke unten rechts.
Ist alles eingerichtet, gibt es „Assetto Corsa starten“ und „Deinstallieren …“ (holt das Original-Startprogramm
zurück, entfernt CSP und den Startmenü-Eintrag, auf Wunsch auch die Windows-Umgebung; Spiel, Autos, Strecken
und Mods bleiben). Ein eigenes Hintergrundbild: `~/.config/ac-einrichten/hintergrund.jpg`.

## Was das Programm macht (und was nicht)

Die ganze Arbeit macht das unveränderte Skript `ac_einrichten/vendor/assetto-corsa-setup`.
Die Oberfläche startet es, liest seine Ausgabe mit und zeigt Schritte, Fortschritt und Fehler in
einfachen Worten. Das Skript tut Folgendes:

- Steam und das Spiel finden (nativ, Flatpak, Snap, mehrere Bibliotheken)
- GE-Proton laden (mit Prüfsumme) und für Assetto Corsa in Steam einstellen
- Content Manager laden und anstelle des Original-Startprogramms einsetzen
  (das Original bleibt als `AssettoCorsa_original.exe` erhalten)
- Custom Shaders Patch (CSP) installieren
- Das Spiel einmal starten, damit Proton die Windows-Umgebung aufbaut
- Schriften und Skalierung für den Content Manager einrichten, Startmenü-Eintrag und
  `acmanager://`-Links anlegen

Zusätzlich zum Skript gibt es nur: Spielstart, Deinstallation und die Anzeige „Arbeitet gerade“. Die Oberfläche lässt zusätzliche Dinge des Skripts (Pure, HUD, LFM,
TheTenths, MOZA) bewusst ausgeschaltet.

Unter „Erweitert“ stehen drei Einstellungen, die das Skript selbst kennt: Proton-Version,
CSP ja oder nein, Windows-Umgebung neu aufbauen.

## Wichtig zu wissen

- **Proton-Version:** Die Quellen widersprechen sich. Voreingestellt ist `GE-Proton11-7` (vom Skript
  getestet). Eine Quelle meldet, dass neuere Wine-Versionen CSP blockieren, und empfiehlt
  `GE-Proton9-20`. Wenn das Spiel mit CSP nicht startet, die zweite Version unter „Erweitert“ probieren.
- **Hilfsprogramm `protontricks`:** Ohne es werden Schriften übersprungen und der Content Manager
  sieht schlecht aus. Das Programm zeigt einen Hinweis, installiert es aber nicht selbst.
  Bitte über die Software-Verwaltung der Distribution nachinstallieren.
- **Festplatte:** Das Spiel gehört auf eine Linux-Festplatte (ext4 oder btrfs), nicht auf NTFS.
- **Nicht getestet** mit dem echten Spiel. Getestet sind die Auswertung der Skript-Ausgabe,
  die Fehlertexte, die Vorprüfung und der Ablauf der Oberfläche mit einem Test-Skript (52 Tests).
  Das Skript selbst wurde laut seiner Seite nur unter Arch Linux getestet.
- **AppImage:** Qt braucht auf manchen Systemen die Bibliothek `libxcb-cursor0`
  (Fedora/Nobara: `libxcb-cursor`). Fehlt sie, startet das Fenster nicht.

## Herkunft und Lizenz

Dieses Programm steht unter der **GPL-2.0** (Datei `LICENSE`), weil es das folgende Skript enthält:

- `assetto-corsa-setup` von crmne, <https://github.com/crmne/assetto-corsa-setup> (GPL-2.0),
  eine nicht-interaktive Erweiterung von
- `assettocorsa-linux-setup` von sihawido, <https://github.com/sihawido/assettocorsa-linux-setup> (GPL-2.0).

Das Skript liegt unverändert in `ac_einrichten/vendor/`. Der Hinweis auf den
Fehler im sihawido-Skript (nie gesetzte Variable) betrifft dieses Skript nicht.
Ideen für die Prüfliste stammen außerdem aus <https://github.com/datboip/assetto-corsa-csp-linux>.

Der Content Manager, CSP, GE-Proton und die Selawik-Schrift sind **nicht** enthalten.
Das Skript lädt sie von ihren Webseiten (acstuff.club, GitHub). Sie haben eigene Lizenzen.

## Selbst bauen

```
python3 -m pytest tests          # Tests
bash build/baue-appimage.sh      # AppImage (braucht uv und Internet)
```

Auf GitHub baut `.github/workflows/appimage.yml` das AppImage bei jedem Tag `v…` oder per Knopf.
