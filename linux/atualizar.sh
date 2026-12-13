#!/bin/sh
set -eu
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
export GIT_TERMINAL_PROMPT=0
[ "$(id -u)" = 0 ] || { echo 'Execute sudo codut-atualizar.' >&2; exit 1; }
exec 9>/run/lock/codut-atualizacao.lock
flock -n 9 || { echo 'Uma atualização já está em andamento.' >&2; exit 1; }
exec /usr/bin/python3 -I /usr/local/lib/codut-jogos/atualizar.py "$@"
