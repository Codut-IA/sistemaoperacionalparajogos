#!/bin/sh
# Executar numa sessão X11 de testes, como usuário normal, após instalar o kit.
set -eu
base=/usr/local/lib/codut-jogos
modo=${1:-normal}
tmp=$(mktemp -d)
session=''
limpar() {
    if [ -n "$session" ]; then
        kill "$session" 2>/dev/null || true
        wait "$session" 2>/dev/null || true
    fi
    cat "$tmp/inicio.log" 2>/dev/null || true
    grep -E 'Codut Jogos:|Openbox-Message:|mkdir:' "$HOME/.xsession-errors" 2>/dev/null | tail -12 || true
    rm -rf -- "$tmp"
}
trap limpar EXIT
export XDG_CONFIG_HOME="$tmp/config" XDG_STATE_HOME="$tmp/estado"
mkdir -p "$XDG_CONFIG_HOME" "$XDG_STATE_HOME"
printf 'XDG_DESKTOP_DIR="%s/Desktop"\n' "$tmp" > "$XDG_CONFIG_HOME/user-dirs.dirs"
if [ "$modo" = estado-bloqueado ]; then
    touch "$XDG_STATE_HOME/codut-jogos"
fi
# Usar a mesma entrada e o mesmo wrapper X11 que o LightDM chama no Debian.
entrada=$(sed -n 's/^Exec=//p' /usr/share/xsessions/codut-jogos.desktop)
test -x "$entrada"
/etc/X11/Xsession "$entrada" > "$tmp/inicio.log" 2>&1 &
session=$!
esperar() {
    for i in $(seq 1 40); do
        if "$@"; then return; fi
        sleep 0.5
    done
    return 1
}
esperar sh -c 'wmctrl -m | grep -qi Openbox'
esperar sh -c 'pgrep -u "$(id -u)" -x tint2 >/dev/null'
"$base/aplicativos.py" arquivos &
esperar sh -c 'wmctrl -lx | grep -i pcmanfm | grep -iv desktop | grep -q .'
xterm -T CODUT-TESTE &
esperar sh -c 'wmctrl -l | grep -q CODUT-TESTE'
wmctrl -a CODUT-TESTE
xdotool key alt+F4
esperar sh -c '! wmctrl -l | grep -q CODUT-TESTE'
xdotool key super+space
esperar sh -c 'pgrep -u "$(id -u)" -x jgmenu >/dev/null'
xdotool key Escape
esperar sh -c '! pgrep -u "$(id -u)" -x jgmenu >/dev/null'
if [ "$modo" = estado-bloqueado ]; then
    test -f "$XDG_STATE_HOME/codut-jogos"
    grep -q 'Codut Jogos: a criação dos atalhos será tentada' "$HOME/.xsession-errors"
else
    test -f "$tmp/Desktop/codut-uncharted.desktop"
    test -f "$XDG_STATE_HOME/codut-jogos/atalhos-v2"
fi
openbox --exit
wait "$session"
session=''
echo "Sessão X11 ($modo), painel, arquivos, menu, Alt+F4 e saída normal verificados."
