#!/bin/sh
log=$1
shift
read -r inicio restante < /proc/uptime
{
    printf '\n[%s]' "$(date '+%Y-%m-%d %H:%M:%S')"
    printf ' %s' "$@"
    printf '\n'
    "$@"
} >> "$log" 2>&1
rc=$?

if [ "$rc" -ne 0 ]; then
    mensagem="A Steam encerrou com código $rc. Consulte Diagnóstico da Steam no menu Iniciar.

$log"
elif awk -v inicio="$inicio" '{ exit ($1 - inicio < 12) }' /proc/uptime; then
    exit 0
elif pgrep -u "$(id -u)" -x steam >/dev/null; then
    # A primeira instância recebeu o pedido de abertura.
    exit 0
else
    mensagem='A Steam terminou antes de abrir uma janela. Consulte Diagnóstico da Steam ou abra Steam alternativa (Flatpak) pelo menu Iniciar.'
fi
printf '%s\n' "$mensagem" >&2
zenity --error --no-markup --title=Steam --text "$mensagem"
exit 1
