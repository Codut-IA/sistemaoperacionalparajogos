"""Linux: python3 tests/medir-reabertura.py [--com-montagem] ../checkout-anterior ."""
import argparse
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

# Exercita o caminho já montado do auxiliar de cada checkout sem sudo nem montagem de dispositivos.
AUXILIAR_LOCAL = """
import os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import vincular
vincular.MONTAGEM = Path('/dev/shm')
vincular.JOGO = Path(sys.argv[2]).relative_to(vincular.MONTAGEM)
if not os.path.ismount(vincular.MONTAGEM):
    raise RuntimeError('/dev/shm precisa ser um ponto de montagem')
vincular.main()
"""

# Um interpretador novo por abertura.
SONDA = """
import os, resource, sys, time
from pathlib import Path

origem, local = map(Path, sys.argv[1:3])
auxiliar = sys.argv[3]
chamadas = 0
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
uncharted.MONTAGEM = Path('/dev/shm') if auxiliar else local

def executar(nome):
    global chamadas
    chamadas += 1
    if auxiliar:
        assert nome == 'vincular.py'
        import subprocess
        subprocess.run([sys.executable, '-I', '-c', auxiliar, str(Path.cwd()), str(origem)], check=True)

uncharted.executar_auxiliar = executar
app, espelho = uncharted.preparar_jogo()
cpu_ms = (time.process_time_ns() - inicio) / 1e6
filhos = resource.getrusage(resource.RUSAGE_CHILDREN)
cpu_ms += 1000 * (filhos.ru_utime + filhos.ru_stime)
assert app == local / uncharted.NOME and espelho == local / 'Game'
rss = next(linha.split()[1] for linha in Path('/proc/self/status').read_text().splitlines()
           if linha.startswith('VmRSS:'))
print(consultas, int('urllib.request' in sys.modules), cpu_ms, rss, chamadas)
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkouts", type=Path, nargs="+")
    parser.add_argument("--amostras", type=int, default=21)
    parser.add_argument("--com-montagem", action="store_true",
                        help="usar uma coleção em /dev/shm e incluir a CPU do auxiliar local")
    args = parser.parse_args()
    if args.amostras < 1:
        parser.error("--amostras precisa ser positivo")
    pastas = [p.resolve() for p in args.checkouts]
    medidas = {p: [] for p in pastas}

    auxiliar = AUXILIAR_LOCAL if args.com_montagem else ""
    with tempfile.TemporaryDirectory(dir="/dev/shm" if args.com_montagem else None) as tmp:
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
                saida = subprocess.check_output([sys.executable, "-c", SONDA, str(origem), str(local), auxiliar],
                                                cwd=pasta / "linux", text=True)
                if i:
                    medidas[pasta].append(tuple(map(float, saida.split())))
    for pasta, valores in medidas.items():
        consultas, rede, cpu, rss, chamadas = map(statistics.median, zip(*valores))
        print(f"{pasta.name} | mediana de {len(valores)} | stat do lançador na origem {consultas:.0f} | "
              f"urllib.request carregado {rede:.0f} | chamadas ao auxiliar {chamadas:.0f} | "
              f"CPU total {cpu:.2f} ms | RSS do lançador {rss:.0f} KiB")


if __name__ == "__main__":
    main()
