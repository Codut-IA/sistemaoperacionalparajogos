"""Linux: python3 tests/medir-reabertura.py ../checkout-anterior ."""
import argparse
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

# Um interpretador novo por abertura. Substituímos somente o auxiliar de montagem.
SONDA = """
import os, sys, time
from pathlib import Path

origem, local = map(Path, sys.argv[1:])
prefixo = str(origem) + os.sep
consultas = 0
stat_original = os.stat

def contar(caminho, *args, **kwargs):
    global consultas
    if isinstance(caminho, (str, os.PathLike)) and os.fspath(caminho).startswith(prefixo):
        consultas += 1
    return stat_original(caminho, *args, **kwargs)

os.stat = contar
inicio = time.process_time_ns()
import uncharted
uncharted.ORIGEM, uncharted.LOCAL = origem, local
uncharted.executar_auxiliar = lambda nome: None
app, espelho = uncharted.preparar_jogo()
cpu_ms = (time.process_time_ns() - inicio) / 1e6
assert app == local / uncharted.NOME and espelho == local / 'Game'
rss = next(linha.split()[1] for linha in Path('/proc/self/status').read_text().splitlines()
           if linha.startswith('VmRSS:'))
print(consultas, int('urllib.request' in sys.modules), cpu_ms, rss)
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkouts", type=Path, nargs="+")
    parser.add_argument("--amostras", type=int, default=21)
    args = parser.parse_args()
    if args.amostras < 1:
        parser.error("--amostras precisa ser positivo")
    pastas = [p.resolve() for p in args.checkouts]
    medidas = {p: [] for p in pastas}

    with tempfile.TemporaryDirectory() as tmp:
        origem, local = Path(tmp) / "origem", Path(tmp) / "local"
        espelho = local / "Game"
        origem.mkdir()
        espelho.mkdir(parents=True)
        (local / "Uncharted-x86_64.AppImage").touch()
        for nome in ("eboot.bin", "big2-ps4_Shipping.elf", "big3-ps4_Shipping.elf", "sce_discmap.plt",
                     "sce_module", "sce_sys", "shareddata", "u1data", "u2data", "u3data"):
            fonte = origem / nome
            if fonte.suffix:
                fonte.touch()
            else:
                fonte.mkdir()
            (espelho / nome).symlink_to(fonte)
        for i in range(args.amostras + 1):
            for pasta in (pastas if i % 2 == 0 else reversed(pastas)):
                saida = subprocess.check_output([sys.executable, "-c", SONDA, str(origem), str(local)],
                                                cwd=pasta / "linux", text=True)
                if i:
                    medidas[pasta].append(tuple(map(float, saida.split())))
    for pasta, valores in medidas.items():
        consultas, rede, cpu, rss = map(statistics.median, zip(*valores))
        print(f"{pasta.name} | mediana de {len(valores)} | stat na origem {consultas:.0f} | "
              f"urllib.request carregado {rede:.0f} | CPU {cpu:.2f} ms | RSS {rss:.0f} KiB")


if __name__ == "__main__":
    main()
