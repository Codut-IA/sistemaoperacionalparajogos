#!/bin/sh
sudo /usr/local/sbin/codut-atualizar
rc=$?
printf '\nPressione Enter para fechar. '
read -r resposta || true
exit "$rc"
