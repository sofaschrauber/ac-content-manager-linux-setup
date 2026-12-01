# Assetto Corsa Content Manager Setup for Linux, version 1.5.1

[Deutsch](README.md) · English

A Linux program that sets up the Content Manager for Assetto Corsa (Steam), including Proton and the CSP graphics extension. You press one button, nothing more to do. The program's interface is in German.

![Start page](bilder/start.png)

## How to use

1. Install Assetto Corsa in Steam and start Steam once.
2. Download `Assetto-Corsa-Content-Manager-einrichten-1.5.1-x86_64.AppImage` from Releases. Right-click, Properties, Permissions: allow "Executable". Then double-click it.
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

The work is done by the script `assetto-corsa-setup` by crmne. It is included unchanged in `ac_einrichten/vendor/`. The interface starts it and shows its steps in plain words.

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
