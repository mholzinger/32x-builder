#!/bin/sh
# Run ON MiSTer after uploading the bundle's ROMs and MGLs. Never scores captures.
set -eu
prefix=${PREFIX:-autoplay-bench}
settle=${WAIT_SECS:-90}
case "$prefix" in ''|*[!a-zA-Z0-9_-]*) echo 'invalid PREFIX' >&2; exit 1;; esac
case "$settle" in ''|*[!0-9]*) echo 'WAIT_SECS must be an integer' >&2; exit 1;; esac
restore_mgl=${RESTORE_MGL:-/media/fat/backrooms-optimized-2026-11-18.mgl}
if [ ! -f "$restore_mgl" ]; then restore_mgl=/media/fat/backrooms-balanced.mgl; fi
[ -f "$restore_mgl" ] || { echo 'Set RESTORE_MGL to an existing launcher' >&2; exit 1; }
for arm in a b c; do [ -f "/media/fat/$prefix-$arm.mgl" ] || exit 1; done
restore() { printf 'load_core %s\n' "$restore_mgl" > /dev/MiSTer_cmd; }
trap restore EXIT
trap 'exit 130' HUP INT TERM
take=0
# Each comparison changes exactly one diagnostic byte: a/b solo, b/c timed pump.
for arm in a b b a b c c b; do
    printf 'load_core /media/fat/%s-%s.mgl\n' "$prefix" "$arm" > /dev/MiSTer_cmd
    remaining=$settle
    while [ "$remaining" -gt 0 ]; do
        chunk=30
        if [ "$remaining" -lt "$chunk" ]; then chunk=$remaining; fi
        sleep "$chunk"
        remaining=$((remaining-chunk))
        echo "settling arm=$arm take=$take remaining=$remaining"
    done
    printf 'screenshot %s-%s-t%s\n' "$prefix" "$arm" "$take" > /dev/MiSTer_cmd
    sleep 2
    take=$((take+1))
done
