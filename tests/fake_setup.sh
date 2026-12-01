#!/usr/bin/env bash
# Nachgebautes Skript für Tests: gleiche Ausgabeformen wie das echte, aber ohne Arbeit.
mode="${FAKE_MODE:-ok}"
echo "==> Found Assetto Corsa"
echo "    /home/test/.local/share/Steam/steamapps/common/assettocorsa (Steam)"
echo "==> Installing GE-Proton11-7"
printf '######                                    14.0%%\r' >&2
printf '##############                            41.5%%\r' >&2
printf '\n' >&2
echo "==> Telling Steam to run Assetto Corsa with GE-Proton11-7"
echo "==> Content Manager"
echo "    downloading..."
echo "==> Custom Shaders Patch"
if [[ "$mode" == "fail" ]]; then
  echo "error: download failed: https://example.invalid/csp.zip" >&2
  echo "error: command failed at line 99: false" >&2
  exit 1
fi
echo "==> Configuring Content Manager"
echo "==> Starting Assetto Corsa once so Proton can build its Wine prefix"
sleep 1
echo "warning: protontricks is not installed; skipping the fonts Custom Shaders Patch needs" >&2
echo "==> Desktop entry"
echo "Done."
