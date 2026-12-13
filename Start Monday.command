#!/bin/bash
# Double-click after extracting the full ZIP.
unset CDPATH PYTHONHOME PYTHONPATH

stop_with_message() {
    printf '\n%s\n' "$1" >&2
    read -r -p "Press Return to close. " _
    exit 1
}

cd -P -- "$(/usr/bin/dirname "$0")" || stop_with_message "Could not open the Monday folder."
[[ -f run.py && -d dashboard ]] || stop_with_message "Extract the entire ZIP, then open Start Monday.command there."

# Check normal install locations instead of searching the download folder.
for python in \
    /Library/Frameworks/Python.framework/Versions/Current/bin/python3 \
    /opt/homebrew/bin/python3 /usr/local/bin/python3 \
    "$HOME"/.local/bin/python3 "$HOME"/.local/bin/python3.[1-9][0-9] \
    /Library/Frameworks/Python.framework/Versions/3.*/bin/python3 \
    /opt/homebrew/bin/python3.[1-9][0-9] /usr/local/bin/python3.[1-9][0-9] \
    /usr/bin/python3
do
    [[ -x "$python" && -f "$python" ]] || continue
    # Avoid launching Apple's developer tools installer on a new Mac.
    if [[ "$python" == /usr/bin/python3 ]]; then
        /usr/bin/xcode-select -p >/dev/null 2>&1 || continue
    fi
    "$python" -I -S -B -c 'import sys; sys.exit(sys.version_info < (3, 10))' >/dev/null 2>&1 || continue
    "$python" -B run.py --live || stop_with_message "Monday stopped. Check the message above."
    exit 0
done

stop_with_message "Install Python 3.10 or newer from https://www.python.org/downloads/macos/ and reopen Start Monday.command."
