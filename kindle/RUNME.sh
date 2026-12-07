#!/bin/sh
# RUNME.sh - KindleBridge dispatch entry (run via ";log runme" in search bar)
#
# This Kindle uses LanguageBreak + KindleBridge (no sh_integration).
# .sh files do NOT appear in the library. dispatch.sh (";log") only runs
# the fixed path /mnt/us/RUNME.sh. dispatch cannot be extended (immutable),
# so we branch inside RUNME.sh on a marker file /mnt/us/.next_action:
#
#   .next_action contains "weread"   -> launch WeRead (interactive, occupies screen)
#   .next_action missing/other       -> calendar refresh (OTA block + screensaver install)
#
# Switch action: edit /mnt/us/.next_action via USB (write "weread" or "calendar"
# or just delete it). The marker is NOT cleared after run, so ;log r repeats
# the same action until you change the marker.

set -u

PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:$PATH
export PATH

LOG=/mnt/us/dash.log
say() { echo "$*"; echo "$(date '+%F %T') $*" >> "$LOG" 2> /dev/null; }

# ---------- read action marker ----------
ACTION=""
if [ -f /mnt/us/.next_action ]; then
    ACTION="$(tr -d '\r\n ' < /mnt/us/.next_action)"
fi
say "===== RUNME start (action=${ACTION:-calendar}) ====="

# ---------- action: weread ----------
if [ "$ACTION" = "weread" ]; then
    say "launching weread-kindle"
    if [ ! -f /mnt/us/weread/launcher/weread.sh ]; then
        say "missing /mnt/us/weread/launcher/weread.sh, abort"
        exit 1
    fi
    sh /mnt/us/weread/launcher/weread.sh
    rc=$?
    say "weread exited (rc=$rc)"
    sync
    exit $rc
fi

# ---------- action: calendar (default) ----------
run_step() {
    name="$1"; script="$2"
    say "---------- RUNME: $name ----------"
    if [ ! -f "$script" ]; then
        say "missing $script, skip"
        return 1
    fi
    sh "$script"
    rc=$?
    if [ "$rc" -ne 0 ]; then
        say "$name failed (rc=$rc), abort"
        return $rc
    fi
    say "$name done"
    return 0
}

# 1) block official OTA (must run before WiFi)
run_step "ota-block" /mnt/us/documents/ota-block.sh || { say "abort"; exit 1; }

# 2) install calendar screensaver (fetch -> validate -> backup -> replace 20 pngs)
run_step "ss-install" /mnt/us/documents/ss-install.sh || { say "abort"; exit 1; }

say "===== RUNME all done ====="
say "press power to sleep, screensaver should show calendar + Tianjin weather"
sync
