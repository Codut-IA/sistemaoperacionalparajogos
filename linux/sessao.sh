#!/bin/sh
set -u
base=/usr/local/lib/codut-jogos
export XDG_CURRENT_DESKTOP=Codut
export XDG_SESSION_DESKTOP=codut-jogos
if [ -z "${DBUS_SESSION_BUS_ADDRESS:-}" ]; then
    bus=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/bus
    if [ -S "$bus" ]; then
        export DBUS_SESSION_BUS_ADDRESS="unix:path=$bus"
    else
        exec dbus-run-session -- "$0"
    fi
fi

# Preferência GTK desta sessão. A configuração pessoal continua tendo precedência.
export XDG_CONFIG_DIRS="$base/xdg:${XDG_CONFIG_DIRS:-/etc/xdg}"

cfg=${XDG_CONFIG_HOME:-"$HOME/.config"}
estado=${XDG_STATE_HOME:-"$HOME/.local/state"}/codut-jogos
preparar_atalhos() {
    if [ ! -f "$cfg/user-dirs.dirs" ]; then
        xdg-user-dirs-update || return 1
    fi
    [ ! -f "$estado/atalhos-v2" ] || return 0
    desktop=$(xdg-user-dir DESKTOP) || return 1
    [ -n "$desktop" ] && [ "$desktop" != "$HOME" ] || return 0
    mkdir -p "$desktop" "$estado" || return 1
    for item in /usr/local/share/applications/codut-*.desktop; do
        destino="$desktop/${item##*/}"
        if [ ! -e "$destino" ] && [ ! -L "$destino" ]; then
            install -m 755 "$item" "$destino" || return 1
        fi
    done
    touch "$estado/atalhos-v2"
}

# O Openbox determina a duração da sessão. As preferências e os atalhos são opcionais.
printf '%s\n' 'Codut Jogos: iniciando Openbox.' >&2
/usr/bin/openbox --config-file "$base/openbox.xml" &
wm=$!
barra=''
desktop_pid=''
encerrar() {
    trap - EXIT HUP INT TERM
    for pid in "$barra" "$desktop_pid" "$wm"; do
        if [ -n "$pid" ]; then kill "$pid" 2>/dev/null || true; fi
    done
}
trap encerrar EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

dbus-update-activation-environment --systemd DISPLAY XDG_CURRENT_DESKTOP XDG_SESSION_DESKTOP || true
if [ -n "${XAUTHORITY:-}" ]; then dbus-update-activation-environment --systemd XAUTHORITY || true; fi
tint2 -c "$base/tint2rc" &
barra=$!
xsetroot -solid '#101420'
xset s off
xset -dpms 2>/dev/null || true

perfil="$cfg/pcmanfm/codut"
if [ ! -e "$perfil/desktop-items-0.conf" ]; then
    if ! (mkdir -p "$perfil" && cp "$base/desktop-items.conf" "$perfil/desktop-items-0.conf"); then
        printf '%s\n' 'Codut Jogos: falha ao preparar o perfil do PCManFM.' >&2
    fi
fi
pcmanfm --profile=codut --desktop &
desktop_pid=$!
preparar_atalhos || printf '%s\n' 'Codut Jogos: a criação dos atalhos será tentada na próxima sessão.' >&2
if [ -S "${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/systemd/private" ]; then
    systemctl --user --no-block start codut-aplicativos.service || true
fi
wait "$wm"
rc=$?
wm=''
printf 'Codut Jogos: Openbox encerrou com código %s.\n' "$rc" >&2
exit "$rc"
