#!/bin/bash
# Start imgrank from a desktop launcher: launch.sh [folder]. Without a folder it asks for one. Opens the page in the browser.
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
last=$(head -n 1 "${XDG_CACHE_HOME:-$HOME/.cache}/imgrank/folders" 2>/dev/null)
dir="$1"; [ -n "$dir" ] || dir=$(zenity --file-selection --directory --title="Folder with images to rank" --filename="${last:-$HOME}/") || exit 0
dir=$(realpath "$dir")
for p in $(pgrep -u "$USER" -f '^[^ ]*python3 -m imgrank'); do   # the same folder is already open: only show it, two programs must not write to one log
    while IFS= read -r -d '' a; do if [ "$a" -ef "$dir" ]; then port=$(ss -ltnp | sed -n "s/.*:\([0-9]\+\) .*pid=$p,.*/\1/p"); [ -n "$port" ] && { xdg-open "http://localhost:$port"; exit; }; fi; done < "/proc/$p/cmdline"
done
port=8377; while ss -ltn | grep -q ":$port "; do port=$((port+1)); done
( until curl -s -o /dev/null "http://localhost:$port"; do sleep 0.3; done; xdg-open "http://localhost:$port" ) & w=$!
echo "imgrank: $dir   (Quit in the page, Ctrl+C, or closing this window ends it, your ranking is saved all the time)"
python3 -m imgrank "$dir" --port $port || { kill $w 2>/dev/null; read -rp "imgrank ended with an error, press Enter to close"; }
kill $w 2>/dev/null; true
