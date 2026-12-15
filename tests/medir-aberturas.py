"""Linux: python3 tests/medir-aberturas.py ../checkout-anterior ."""
import argparse
import hashlib
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile


SONDA = """
import io, json, os, subprocess, sys, time, urllib.request
from pathlib import Path
import aplicativos, uncharted

fonte, local = map(Path, sys.argv[1:3])
uncharted.LOCAL = local
uncharted.ORIGEM = local / "origem"
uncharted.executar_auxiliar = lambda nome: None
url = "https://github.com/spacepepperoni/uncharted_Linux/releases/download/teste/" + uncharted.NOME
asset = dict(name=uncharted.NOME, size=fonte.stat().st_size, browser_download_url=url, digest=sys.argv[3])
metadata = json.dumps({"assets": [asset]}).encode()
outro = [0, 0, 0, 0]
downloads = entregas = lidos = 0

class Transferencia(io.FileIO):
    def readinto(self, buffer):
        global lidos
        tamanho = super().readinto(buffer)
        lidos += tamanho
        return tamanho

def consultar(req, timeout):
    global downloads, outro
    if req != url:
        return io.BytesIO(metadata)
    downloads += 1
    if sys.argv[4] == "primeiro":
        # O segundo processo aciona o atalho enquanto o primeiro espera o corpo da resposta.
        saida = subprocess.check_output([*sys.orig_argv[:-1], "segundo"], text=True, timeout=30)
        outro = list(map(float, saida.split()))
    return Transferencia(fonte, "r")

def cliente(app, argv0):
    global entregas
    if not os.access(app, os.X_OK) or os.environ["BB_GAME_DIR"] != str(local / "Game"):
        raise RuntimeError("O cliente não recebeu o jogo preparado.")
    entregas += 1

urllib.request.urlopen = consultar
os.execl = cliente
inicio = time.process_time_ns()
aplicativos.iniciar("uncharted")
cpu_ms = (time.process_time_ns() - inicio) / 1e6
print(*(a + b for a, b in zip((downloads, lidos, entregas, cpu_ms), outro, strict=True)))
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkouts", type=Path, nargs="+")
    parser.add_argument("--mib", type=int, default=64)
    parser.add_argument("--amostras", type=int, default=11)
    args = parser.parse_args()
    if min(args.mib, args.amostras) < 1:
        parser.error("O tamanho e a quantidade de amostras precisam ser positivos.")
    pastas = [p.resolve() for p in args.checkouts]
    medidas = {p: [] for p in pastas}
    with tempfile.TemporaryDirectory() as tmp:
        fonte = Path(tmp) / "origem.AppImage"
        with fonte.open("wb") as arquivo:
            arquivo.write(b"\x7fELF")
            arquivo.truncate(args.mib * 1024 * 1024)
        with fonte.open("rb") as arquivo:
            digest = "sha256:" + hashlib.file_digest(arquivo, "sha256").hexdigest()
        for i in range(args.amostras + 1):
            for pasta in (reversed(pastas) if i % 2 else pastas):
                with tempfile.TemporaryDirectory(dir=tmp) as local:
                    (Path(local) / ".pasta-indicada").touch()
                    cmd = [sys.executable, "-c", SONDA, fonte, local, digest, "primeiro"]
                    saida = subprocess.check_output(cmd, cwd=pasta / "linux", text=True, timeout=60)
                    reabertura = subprocess.check_output([*cmd[:-1], "instalado"], cwd=pasta / "linux",
                                                         text=True, timeout=30)
                    downloads, lidos, entregas, cpu_instalado = map(float, reabertura.split())
                    if (downloads, lidos, entregas) != (0, 0, 1):
                        raise RuntimeError("A abertura do AppImage instalado precisa chegar diretamente ao cliente.")
                if i:
                    medidas[pasta].append((*map(float, saida.split()), cpu_instalado))
    for pasta, valores in medidas.items():
        downloads, lidos, entregas, cpu, cpu_instalado = map(statistics.median, zip(*valores))
        print(f"{pasta.name} | mediana de {len(valores)} pares | downloads {downloads:.0f} | "
              f"dados lidos {lidos / 2**20:.1f} MiB | entregas ao cliente {entregas:.0f} | CPU {cpu:.2f} ms | "
              f"CPU da abertura única já instalada {cpu_instalado:.3f} ms")


if __name__ == "__main__":
    main()
