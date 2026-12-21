#!/bin/bash
set -u

adb=/etc/profiles/per-user/nalt/bin/adb
if [ ! -x "$adb" ]; then
  adb=/nix/store/vhdqxblmlszvg32d3rj7zz7szhxfwmy8-android-tools-37.0.0p1/bin/adb
fi
serial=G0911B060353014A

while true; do
  if "$adb" -s "$serial" get-state >/dev/null 2>&1; then
    if ! "$adb" -s "$serial" reverse --list 2>/dev/null | /usr/bin/grep -q "tcp:50021 tcp:50021"; then
      "$adb" -s "$serial" reverse tcp:50021 tcp:50021 >/dev/null 2>&1 || true
    fi
  fi
  sleep 10
done
