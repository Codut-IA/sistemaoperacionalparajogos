#!/bin/sh
# O cliente do Sober gerencia a instalação e as atualizações do Roblox.
estado=${XDG_STATE_HOME:-"$HOME/.local/state"}/codut-jogos
if ! mkdir -p "$estado"; then
    exec flatpak run org.vinegarhq.Sober
fi
log="$estado/roblox.log"
if flatpak run org.vinegarhq.Sober >"$log" 2>&1; then
    exit 0
else
    rc=$?
fi
zenity --error --no-markup --title='Roblox (Sober)' --text="O Sober encerrou com código $rc. Tente Iniciar → Aplicativos → Atualizar Roblox (Sober).

Registro da abertura: $log
Registros do Sober: $HOME/.var/app/org.vinegarhq.Sober/data/sober/sober_logs/"
exit "$rc"
