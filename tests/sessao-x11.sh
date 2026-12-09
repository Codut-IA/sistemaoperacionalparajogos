#!/bin/sh
# Executar numa sessão X11 de testes, como usuário normal, após instalar o kit.
set -eu
base=/usr/local/lib/codut-jogos
"$base/sessao.sh" > "$HOME/sessao-teste.log" 2>&1 &
session=$!
trap 'kill "$session" 2>/dev/null || true; cat "$HOME/sessao-teste.log"' EXIT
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
echo 'Sessão X11, painel, arquivos, menu e Alt+F4 verificados.'
