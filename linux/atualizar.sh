#!/bin/sh
set -eu
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
[ "$(id -u)" = 0 ] || { echo 'Execute sudo codut-atualizar.' >&2; exit 1; }
exec 9>/run/lock/codut-atualizacao.lock
flock -n 9 || { echo 'Uma atualização já está em andamento.' >&2; exit 1; }
repo=https://github.com/Codut-IA/sistemaoperacionalparajogos.git
estado=/var/lib/codut-jogos
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
echo 'Consultando a versão no GitHub…'
git clone --quiet --depth=1 --single-branch --branch main "$repo" "$tmp/src"
rev=$(git -C "$tmp/src" rev-parse HEAD)
if [ -f "$estado/revisao" ] && [ "$(cat "$estado/revisao")" = "$rev" ]; then
    echo "O sistema já usa a revisão $rev."
    exit 0
fi
/bin/sh "$tmp/src/linux/instalar.sh"
install -d "$estado"
printf '%s\n' "$rev" > "$estado/revisao.nova"
mv -f "$estado/revisao.nova" "$estado/revisao"
echo "Atualização concluída: $rev. Termine a sessão e entre novamente para carregar o desktop."
