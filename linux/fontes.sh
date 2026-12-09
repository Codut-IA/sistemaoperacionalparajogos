#!/bin/sh
# Amplia os componentes do espelho Debian existente, preservando Signed-By.
set -eu
lista=/etc/apt/sources.list.d/codut-jogos.sources
legado='Types: deb
URIs: https://deb.debian.org/debian
Suites: trixie
Components: contrib non-free non-free-firmware
Signed-By: /usr/share/keyrings/debian-archive-keyring.gpg'
if [ -f "$lista" ] && [ "$(cat "$lista")" = "$legado" ]; then
    mv -f "$lista" "$lista.anterior"
fi
for f in /etc/apt/sources.list /etc/apt/sources.list.d/*.list /etc/apt/sources.list.d/*.sources; do
    [ -f "$f" ] || continue
    t=$(mktemp)
    # Só a distribuição principal recebe os componentes de jogos.
    case "$f" in
      *.sources)
        awk 'BEGIN { RS=""; FS="\n"; ORS="\n\n" }
        {
            if ($0 ~ /(^|\n)Types:[^\n]*[[:blank:]]deb([[:blank:]]|\n|$)/ &&
                $0 ~ /(^|\n)URIs:[^\n]*https?:\/\/[^\/[:space:]]*debian\.org\/debian([\/[:space:]]|$)/ &&
                $0 ~ /(^|\n)Suites:[^\n]*[[:blank:]]trixie([[:blank:]]|\n|$)/ &&
                $0 !~ /(^|\n)Enabled:[[:blank:]]*no([[:space:]]|$)/) {
                for (i=1;i<=NF;i++) {
                    if ($i ~ /^Components:/) {
                        n=split("contrib non-free non-free-firmware",a," ")
                        for(j=1;j<=n;j++) if(index(" " $i " "," " a[j] " ")==0) $i=$i " " a[j]
                    }
                    if ($i ~ /^Architectures:/ && index(" " $i " "," amd64 ") && !index(" " $i " "," i386 ")) $i=$i " i386"
                }
            }
            out=$1; for(i=2;i<=NF;i++) out=out "\n" $i; print out
        }' "$f" > "$t";;
      *)
        awk '/^deb[[:blank:]]/ && /https?:\/\/[^\/[:space:]]*debian\.org\/debian\/?[[:blank:]]+trixie[[:blank:]]/ {
            pos=index($0,"#"); note=""; if(pos){note=substr($0,pos);$0=substr($0,1,pos-1)}
            sub(/arch=amd64\]/,"arch=amd64,i386]"); sub(/arch=amd64 /,"arch=amd64,i386 ")
            n=split("contrib non-free non-free-firmware",a," ")
            for(j=1;j<=n;j++) if(!index(" " $0 " "," " a[j] " ")) $0=$0 " " a[j]
            if(note!="") $0=$0 " " note
        } {print}' "$f" > "$t";;
    esac
    if ! cmp -s "$f" "$t"; then cat "$t" > "$f"; fi
    rm -f -- "$t"
done
