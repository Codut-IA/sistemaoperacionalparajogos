#!/bin/sh
# Teste em Debian amd64 com wine64, wixl, msitools, gcc-mingw-w64-x86-64 e um DISPLAY.
set -eu
base=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
export WINEPREFIX="$tmp/prefixo" WINEDEBUG=-all
cat > teste.c <<'C'
#include <stdio.h>
int main(void) { puts("CODUT-EXE-OK"); return 0; }
C
x86_64-w64-mingw32-gcc -s -o "Programa de teste.exe" teste.c
cat > teste.wxs <<'XML'
<Wix xmlns="http://schemas.microsoft.com/wix/2006/wi">
  <Product Id="*" Name="Teste Codut" Language="1033" Version="1.0.0" Manufacturer="Codut"
           UpgradeCode="8BB67AD4-9B01-40C0-908C-C6BDAA539EDE">
    <Package InstallerVersion="200" Compressed="yes" InstallScope="perMachine"/>
    <Media Id="1" Cabinet="dados.cab" EmbedCab="yes"/>
    <Directory Id="TARGETDIR" Name="SourceDir">
      <Directory Id="ProgramFiles64Folder">
        <Directory Id="APPDIR" Name="Teste Codut">
          <Component Id="App" Guid="4568E17B-DF6B-4B8C-B93E-89B9AC8FEFC9" Win64="yes">
            <File Id="Programa" Source="Programa de teste.exe" KeyPath="yes"/>
          </Component>
        </Directory>
      </Directory>
    </Directory>
    <Feature Id="Completo" Level="1"><ComponentRef Id="App"/></Feature>
  </Product>
</Wix>
XML
wixl -a x64 -o "Instalar teste.msi" teste.wxs
sed 's/EmbedCab="yes"/EmbedCab="no"/' teste.wxs > externo.wxs
wixl -a x64 -o "Instalar com CAB.msi" externo.wxs
# O wixl gera o MSI externo, mas o CAB é separado a partir da mesma carga.
msiinfo extract "Instalar teste.msi" dados.cab > dados.cab
test -s dados.cab
msiinfo export "Instalar com CAB.msi" Media | tr -d '\r' | grep -F 'dados.cab'
PYTHONPATH="$base/linux" python3 - <<'PY'
from pathlib import Path
from windows import empacotar
for instalador in (Path("Programa de teste.exe"), Path("Instalar teste.msi")):
    empacotar(instalador, instalador.with_suffix(".deb"))
empacotar(Path("Instalar com CAB.msi"), Path("conjunto.deb"), [Path("dados.cab")])
PY
for deb in ./*.deb; do dpkg-deb -x "$deb" extraido; done
set -- extraido/usr/share/codut-windows/*/*.exe
wine "$PWD/$1" | tr -d '\r' | grep -Fx CODUT-EXE-OK
set -- extraido/usr/share/codut-windows/*/*.msi
wine msiexec /i "$(winepath -w "$PWD/$1")" /qn
wine "$WINEPREFIX/drive_c/Program Files/Teste Codut/Programa de teste.exe" | tr -d '\r' | grep -Fx CODUT-EXE-OK
wineserver -w
export WINEPREFIX="$tmp/verificacao-wine"
mkdir -p "$WINEPREFIX"
wineserver -p120
pgrep -u "$(id -u)" -r R,S,D,T,t,I -lx 'wineserver(32|64)?'
XDG_STATE_HOME="$tmp/estado" FLATPAK_USER_DIR="$tmp/flatpak" sh "$base/linux/atualizar-apps.sh" > "$tmp/adiamento"
grep -F 'Cliente de jogo ativo.' "$tmp/adiamento"
test ! -e "$tmp/estado/codut-jogos/apps-dia"
(
    set -x
    cd "$tmp"
    apt-get -qq download time
    set -- ./time_*.deb
    dpkg-deb -x "$1" "$tmp/gnu-time"
)
cat > "$tmp/antes.sh" <<'CODUT_ANTERIOR'
#!/bin/sh
# Uma tentativa por dia ao entrar no Codut, sem instalar programas opcionais.
set -eu
estado=${XDG_STATE_HOME:-"$HOME/.local/state"}/codut-jogos
mkdir -p "$estado"
exec 9>"$estado/atualizar-apps.lock"
flock -n 9 || exit 0
hoje=$(date +%F)
if [ -f "$estado/apps-dia" ] && [ "$(cat "$estado/apps-dia")" = "$hoje" ]; then
    exit 0
fi
if pgrep -u "$(id -u)" -x 'steam|sober|sober_services|bottles|wineserver|bb-probe' >/dev/null; then
    exit 0
fi
for app in org.vinegarhq.Sober com.usebottles.bottles; do
    if flatpak info --user "$app" >/dev/null 2>&1; then
        flock -n "$estado/flatpak-$app.lock" flatpak update --user --noninteractive -y "$app"
    fi
done
printf '%s\n' "$hoje" > "$estado/apps-dia"
CODUT_ANTERIOR
python3 - "$tmp" "$base/linux/atualizar-apps.sh" <<'PY'
import os, platform, resource, statistics, subprocess, sys, tempfile
from pathlib import Path
tmp, atual = map(Path, sys.argv[1:])
revisoes = {"antes": tmp/"antes.sh", "depois": atual}
print("AMBIENTE", Path("/etc/debian_version").read_text().strip(), platform.machine(), flush=True)
print(next(l for l in Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")), flush=True)
for comando in (["flatpak", "--version"], ["wine", "--version"], ["pgrep", "-lu", str(os.getuid()), "-r", "R,S,D,T,t,I", "-x", "wineserver(32|64)?"]):
    subprocess.run(comando, check=True)
for cenario in ("wine-ativo", "ocioso"):
    if cenario == "ocioso":
        subprocess.run(["wineserver", "-k"], check=True)
        subprocess.run(["wineserver", "-w"], check=True)
    valores = {chave: [] for chave in revisoes}
    for i in range(32):
        for chave in (reversed(revisoes) if i % 2 else revisoes):
            with tempfile.TemporaryDirectory(dir=tmp) as estado:
                env = dict(os.environ, XDG_STATE_HOME=estado, FLATPAK_USER_DIR=str(tmp/"flatpak-vazio"))
                memoria = tmp/"rss"
                cmd = [tmp/"gnu-time/usr/bin/time", "-o", memoria, "-f", "%M", "/bin/sh", revisoes[chave]]
                antes = resource.getrusage(resource.RUSAGE_CHILDREN)
                subprocess.run(cmd, env=env, check=True, stdout=subprocess.DEVNULL)
                depois = resource.getrusage(resource.RUSAGE_CHILDREN)
                cpu = 1000 * (depois.ru_utime-antes.ru_utime + depois.ru_stime-antes.ru_stime)
                esperado = cenario == "ocioso" or chave == "antes"
                if (Path(estado)/"codut-jogos/apps-dia").is_file() != esperado:
                    raise RuntimeError(f"estado inesperado: {cenario} {chave}")
                if i:
                    valores[chave].append((cpu, int(memoria.read_text())))
    for chave, medidas in valores.items():
        cpu, rss = map(statistics.median, zip(*medidas))
        print(f"MEDICAO {cenario} {chave} n={len(medidas)} CPU={cpu:.3f}ms maxRSS={rss:.0f}KiB", flush=True)
PY
set -- extraido/opt/codut-windows/*/*.msi
export WINEPREFIX="$tmp/externo"
wine msiexec /i "$(winepath -w "$PWD/$1")" /qn
wine "$WINEPREFIX/drive_c/Program Files/Teste Codut/Programa de teste.exe" | tr -d '\r' | grep -Fx CODUT-EXE-OK
wineserver -w
