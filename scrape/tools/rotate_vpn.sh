#!/bin/bash
# Switch VPN Super to another London server by clicking through its window.
# Usage: tools/rotate_vpn.sh N    (N = 1..9, position in the UK list: 1=London107, 2=London133, 3=London101, ...)
# Assumes: VPN Super is open and showing "Connection Details" (where it lands after connecting),
# UK is the selected group, and you don't touch the mouse for ~15 s.
set -e
cd "$(dirname "$0")"
[ -x ./click ] || swiftc -O click.swift -o click
N=${1:-2}
read X Y <<<"$(osascript -e 'tell application "VPN Super" to activate' -e 'delay 0.5' \
  -e 'tell application "System Events" to tell process "vpn" to set p to position of window 1' \
  -e 'return ((item 1 of p) as string) & " " & ((item 2 of p) as string)')"
s() { echo "$X + $1" | bc; }; t() { echo "$Y + $1" | bc; }   # offsets in window points
c() { osascript -e 'tell application "VPN Super" to activate'; sleep 0.3; ./click "$(s "$1")" "$(t "$2")"; sleep "$3"; }

OLD=$(curl -s --max-time 8 https://api.ipify.org || echo "?")
c 22 81 1.5                         # back arrow -> main screen
c 296 122 1.5                       # Location row -> list
c 188 257 1.5                       # expand UnitedKingdom (top of list once selected)
c 296 "$(echo "313 + ($N - 1) * 53.9" | bc)" 8   # pick server N (auto-connects)
NEW=$(curl -s --max-time 8 https://api.ipify.org || echo "?")
echo "old IP: $OLD  new IP: $NEW"
[ "$OLD" != "$NEW" ]
