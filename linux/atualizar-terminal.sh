#!/bin/sh
atualizador=/usr/local/sbin/codut-atualizar
printf '%s\n' 'Atualizar o Codut Jogos' 'Verificando a autorização desta conta…'
if sudo -l "$atualizador" >/dev/null; then
    sudo "$atualizador"
    rc=$?
else
    printf '\n%s\n' 'A atualização precisa de uma conta administradora.'
    printf 'Usar a senha de root do Debian? [s/N] '
    read -r resposta || exit 1
    case "$resposta" in
        [sS]) su -c "$atualizador"; rc=$? ;;
        *) exit 1 ;;
    esac
fi
printf '\nPressione Enter para fechar. '
read -r resposta || true
exit "$rc"
