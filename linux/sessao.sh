#!/bin/sh
set -eu
base=/usr/local/lib/codut-jogos
export XDG_CURRENT_DESKTOP=Codut
export XDG_SESSION_DESKTOP=codut-jogos
if [ -z "${DBUS_SESSION_BUS_ADDRESS:-}" ]; then
    if [ -S "${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/bus" ]; then
        export DBUS_SESSION_BUS_ADDRESS="unix:path=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/bus"
    else
        exec dbus-run-session -- "$0"
    fi
fi
dbus-update-activation-environment --systemd DISPLAY XDG_CURRENT_DESKTOP XDG_SESSION_DESKTOP || true
if [ -n "${XAUTHORITY:-}" ]; then dbus-update-activation-environment --systemd XAUTHORITY || true; fi
xsetroot -solid '#101e34'
xset s off
xset -dpms 2>/dev/null || true
cfg=${XDG_CONFIG_HOME:-"$HOME/.config"}
mkdir -p "$cfg/pcmanfm/codut"
if [ ! -e "$cfg/pcmanfm/codut/desktop-items-0.conf" ]; then
    cp "$base/desktop-items.conf" "$cfg/pcmanfm/codut/desktop-items-0.conf"
fi
if [ ! -f "$cfg/user-dirs.dirs" ]; then xdg-user-dirs-update; fi
desktop=$(xdg-user-dir DESKTOP)
estado=${XDG_STATE_HOME:-"$HOME/.local/state"}/codut-jogos
if [ -n "$desktop" ] && [ "$desktop" != "$HOME" ] && [ ! -f "$estado/atalhos-v2" ]; then
    mkdir -p "$desktop" "$estado"
    for item in /usr/local/share/applications/codut-*.desktop; do
        destino="$desktop/${item##*/}"
        [ -e "$destino" ] || install -m 755 "$item" "$destino"
    done
    touch "$estado/atalhos-v2"
fi
openbox --config-file "$base/openbox.xml" &
wm=$!
pcmanfm --profile=codut --desktop &
desktop_pid=$!
tint2 -c "$base/tint2rc" &
barra=$!
trap 'kill "$barra" "$desktop_pid" "$wm" 2>/dev/null || true' EXIT
wait "$wm"
