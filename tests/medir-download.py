"""Linux: TMPDIR=/dev/shm python3 tests/medir-download.py ../checkout-anterior ."""
import argparse
import hashlib
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile


SONDA = """
import io, json, os, resource, sys, time, urllib.request
from pathlib import Path
import uncharted

fonte, local = map(Path, sys.argv[1:3])
uncharted.LOCAL = local
uncharted.ORIGEM = local / 'origem'
uncharted.executar_auxiliar = lambda nome: None
url = 'https://github.com/spacepepperoni/uncharted_Linux/releases/download/teste/' + uncharted.NOME
asset = dict(name=uncharted.NOME, size=fonte.stat().st_size, browser_download_url=url)
if sys.argv[3]:
    asset['digest'] = sys.argv[3]
metadata = json.dumps({'assets': [asset]}).encode()
urllib.request.urlopen = lambda req, timeout: fonte.open('rb') if req == url else io.BytesIO(metadata)

def bytes_lidos():
    with open('/proc/self/io') as arquivo:
        return int(next(l.split()[1] for l in arquivo if l.startswith('rchar:')))

antes = bytes_lidos()
inicio = time.process_time_ns()
app, _ = uncharted.preparar_jogo()
cpu = (time.process_time_ns() - inicio) / 1e6
lidos = bytes_lidos() - antes
assert app.stat().st_size == asset['size'] and os.access(app, os.X_OK)
print(cpu, lidos, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkouts", type=Path, nargs="+")
    parser.add_argument("--mib", type=int, default=128)
    parser.add_argument("--amostras", type=int, default=11)
    args = parser.parse_args()
    if min(args.mib, args.amostras) < 1:
        parser.error("--mib e --amostras precisam ser positivos")
    pastas = [p.resolve() for p in args.checkouts]
    with tempfile.TemporaryDirectory() as tmp:
        fonte = Path(tmp) / "origem.AppImage"
        with fonte.open("wb") as arquivo:
            arquivo.write(b"\x7fELF")
            arquivo.truncate(args.mib * 1024 * 1024)
        with fonte.open("rb") as arquivo:
            digest = "sha256:" + hashlib.file_digest(arquivo, "sha256").hexdigest()
        for publicado in (digest, ""):
            medidas = {p: [] for p in pastas}
            for i in range(args.amostras + 1):
                for pasta in (reversed(pastas) if i % 2 else pastas):
                    with tempfile.TemporaryDirectory(dir=tmp) as local:
                        cmd = [sys.executable, "-c", SONDA, str(fonte), local, publicado]
                        saida = subprocess.check_output(cmd, cwd=pasta / "linux", text=True)
                    if i:
                        medidas[pasta].append(tuple(map(float, saida.split())))
            for pasta, valores in medidas.items():
                cpu, lidos, rss = map(statistics.median, zip(*valores))
                print(f"{pasta.name} | {'com' if publicado else 'sem'} SHA-256 | {args.mib} MiB | "
                      f"n={args.amostras} | CPU {cpu:.2f} ms | leitura lógica {lidos/2**20:.2f} MiB | "
                      f"pico RSS {rss:.0f} KiB")


if __name__ == "__main__":
    main()
