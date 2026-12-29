#!/bin/sh
# usage: shot.sh page.html out.png WxH   (headless Chrome screenshot)
"/c/Program Files/Google/Chrome/Application/chrome.exe" --headless=new --hide-scrollbars --allow-file-access-from-files --user-data-dir="$(cygpath -w "${TMPDIR:-/tmp}/font-shot")" --virtual-time-budget=6000 --window-size="$(echo $3 | tr x ,)" --screenshot="$(cygpath -w "$(realpath -m "$2")")" "file:///$(cygpath -m "$(realpath "$1")")$4" 2>&1 | grep -iv "^$" | tail -2
