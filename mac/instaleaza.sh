#!/bin/bash
# Instalează verificarea știrilor pe Mac (launchd, de două ori pe oră: la minutele 11 și 41).
# Rulare, din folderul depozitului:  bash mac/instaleaza.sh
set -e
DEPOZIT="$(cd "$(dirname "$0")/.." && pwd)"
PLIST="$HOME/Library/LaunchAgents/ro.eurogol.stiri.plist"
mkdir -p "$HOME/Library/LaunchAgents" "$DEPOZIT/.stare-mac"
cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
 <key>Label</key><string>ro.eurogol.stiri</string>
 <key>ProgramArguments</key><array><string>/usr/bin/python3</string><string>$DEPOZIT/mac/verifica.py</string></array>
 <key>StartCalendarInterval</key><array><dict><key>Minute</key><integer>11</integer></dict><dict><key>Minute</key><integer>41</integer></dict></array>
 <key>EnvironmentVariables</key><dict><key>PATH</key><string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string></dict>
 <key>StandardOutPath</key><string>$DEPOZIT/.stare-mac/launchd.log</string>
 <key>StandardErrorPath</key><string>$DEPOZIT/.stare-mac/launchd.log</string>
</dict></plist>
PL
# porneste_agent <plist>: reactivează agentul (poate fi dezactivat cu launchctl disable), îl reîncarcă și reîncearcă;
# eroarea „Bootstrap failed: 5” nu mai oprește instalarea celorlalte rutine.
porneste_agent() {
  local p="$1" eticheta; eticheta="$(basename "$1" .plist)"
  plutil -lint -s "$p" || { echo "  $eticheta: plist invalid"; return 0; }
  launchctl bootout "gui/$(id -u)" "$p" 2>/dev/null || launchctl bootout "gui/$(id -u)/$eticheta" 2>/dev/null || true
  launchctl enable "gui/$(id -u)/$eticheta" 2>/dev/null || true
  for i in 1 2 3 4 5; do
    launchctl bootstrap "gui/$(id -u)" "$p" 2>/dev/null && { echo "  pornit: $eticheta"; return 0; }
    launchctl print "gui/$(id -u)/$eticheta" >/dev/null 2>&1 && { echo "  pornit (deja incarcat): $eticheta"; return 0; }
    sleep 2
  done
  echo "  NU am putut porni $eticheta: $(launchctl bootstrap "gui/$(id -u)" "$p" 2>&1 | head -1)"
  return 0
}
porneste_agent "$PLIST"
echo "Instalat. Test fără Claude: python3 mac/verifica.py --doar-lista"
