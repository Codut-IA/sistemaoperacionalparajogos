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
    printf 'Tempo esgotado ao verificar: %s\n' "$*" >&2
    wmctrl -lxG >&2
    return 1
}
esperar sh -c 'wmctrl -m | grep -qi Openbox'
esperar sh -c 'wmctrl -lx | grep -qi tint2.Tint2'
xterm -T CODUT-TESTE &
esperar sh -c 'wmctrl -l | grep -q CODUT-TESTE'
# A primeira tarefa visível é o xterm. Minimizar/restaurar confirma o alvo do clique.
altura=$(xdotool getdisplaygeometry | cut -d' ' -f2)
linha=$((altura - 24))
janela=$(xdotool search --name '^CODUT-TESTE$' | tail -1)
wmctrl -a CODUT-TESTE
esperar sh -c '[ "$(xdotool getactivewindow)" = "$1" ]' sh "$janela"
xdotool mousemove 250 "$linha" click 3
esperar sh -c 'wmctrl -l | grep -q CODUT-TESTE'
xdotool click 1
esperar sh -c 'xprop -id "$1" _NET_WM_STATE | grep -q _NET_WM_STATE_HIDDEN' sh "$janela"
xdotool click 1
esperar sh -c '[ "$(xdotool getactivewindow)" = "$1" ]' sh "$janela"
xdotool key alt+F4
esperar sh -c '! wmctrl -l | grep -q CODUT-TESTE'
menu_visivel() {
    xdotool search --onlyvisible --class jgmenu >/dev/null 2>&1
}
# Abrir pelo botão real do painel, depois pelo atalho de teclado.
xdotool mousemove 36 "$linha" click 1
esperar menu_visivel
xdotool key Escape
esperar sh -c '! pgrep -u "$(id -u)" -x jgmenu >/dev/null'
xdotool key super+space
esperar menu_visivel
xdotool key Escape
esperar sh -c '! pgrep -u "$(id -u)" -x jgmenu >/dev/null'
# Chegar à primeira ação de Programas Windows pelo teclado, sem executar Bottles.
jgmenu --simple --no-spawn --config-file="$base/jgmenurc" --csv-file="$base/menu.csv" > "$tmp/escolha" &
menu=$!
esperar menu_visivel
xdotool key --delay 100 End Up Up Right Home Return
esperar sh -c 'test -s "$1"' sh "$tmp/escolha"
wait "$menu"
grep -Fx "$base/aplicativos.py bottles" "$tmp/escolha"

# Um instalador com dados ao lado deve abrir o seletor e respeitar Cancelar.
mkdir "$tmp/instalador"
touch "$tmp/instalador/dados de teste.CAB"
PYTHONPATH="$base" python3 -c '
from pathlib import Path
from windows import escolher_anexos
import sys
assert escolher_anexos(Path(sys.argv[1])) is None
' "$tmp/instalador/setup.exe" &
seletor=$!
esperar sh -c 'wmctrl -l | grep -q "Arquivos auxiliares"'
xdotool key Escape
wait "$seletor"

xdotool key super+e
esperar sh -c 'wmctrl -lx | grep -i pcmanfm | grep -iv desktop | grep -q .'
if [ "$modo" = estado-bloqueado ]; then
    test -f "$XDG_STATE_HOME/codut-jogos"
    grep -q 'Codut Jogos: a criação dos atalhos será tentada' "$HOME/.xsession-errors"
else
    test -f "$tmp/Desktop/codut-uncharted.desktop"
    test -f "$XDG_STATE_HOME/codut-jogos/atalhos-v2"
fi
if grep -E 'Invalid context|Unable to load the theme' "$HOME/.xsession-errors"; then exit 1; fi
openbox --exit
wait "$session"
session=''
echo "Sessão X11 ($modo), painel, arquivos, menu, Alt+F4 e saída normal verificados."
