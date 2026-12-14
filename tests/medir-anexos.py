"""Linux, como usuário normal: python3 tests/medir-anexos.py ../checkout-anterior ."""
import argparse
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
from test_windows import exemplo


SONDA = """
import sys, time
inicio = time.process_time_ns()
from pathlib import Path
import windows

jogo = Path(sys.argv[1])
esperados = [jogo.with_name("dados.CAB"), jogo.with_name("parte.BiN")]
def cliente(chave, arquivo, anexos):
    cpu_ms = (time.process_time_ns() - inicio) / 1e6
    if (chave, arquivo, anexos) != ("bottles", jogo, esperados):
        raise RuntimeError("O lançador não entregou o conjunto esperado.")
    rss = next(linha.split()[1] for linha in Path("/proc/self/status").read_text().splitlines()
               if linha.startswith("VmRSS:"))
    print(cpu_ms, rss)

windows.escolher = lambda *args: "0,1"
windows.executar_flatpak = cliente
windows.main()
# Uma segunda busca mede somente as alocações Python, sem interferir no tempo de CPU.
import tracemalloc
tracemalloc.start()
repeticao = windows.escolher_anexos(jogo)
pico = tracemalloc.get_traced_memory()[1]
if repeticao != esperados:
    raise RuntimeError("A busca devolveu uma seleção diferente da esperada.")
print(pico)
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkouts", type=Path, nargs="+")
    parser.add_argument("--amostras", type=int, default=21)
    parser.add_argument("--outros-arquivos", type=int, default=4096)
    args = parser.parse_args()
    if args.amostras < 1 or args.outros_arquivos < 0:
        parser.error("Use ao menos uma amostra e uma quantidade de arquivos não negativa.")
    pastas = [p.resolve() for p in args.checkouts]
    medidas = {p: [] for p in pastas}
    with tempfile.TemporaryDirectory() as tmp:
        pasta_jogo = Path(tmp)
        jogo = pasta_jogo / "jogo.exe"
        jogo.write_bytes(exemplo(".exe"))
        for nome in ("parte.BiN", "dados.CAB"):
            (pasta_jogo / nome).touch()
        for i in range(args.outros_arquivos):
            (pasta_jogo / f"recurso-{i:05d}.pak").touch()
        for i in range(args.amostras + 1):
            for pasta in (reversed(pastas) if i % 2 else pastas):
                saida = subprocess.check_output([sys.executable, "-c", SONDA, jogo],
                                                cwd=pasta / "linux", text=True)
                if i:
                    medidas[pasta].append(tuple(map(float, saida.split())))
    for pasta, valores in medidas.items():
        cpu, rss, pico = map(statistics.median, zip(*valores))
        print(f"{pasta.name} | {args.outros_arquivos} outros arquivos | mediana de {len(valores)} | "
              f"CPU até o Bottles {cpu:.3f} ms | RSS do lançador {rss:.0f} KiB | "
              f"pico de alocações Python da busca {pico / 1024:.1f} KiB")


if __name__ == "__main__":
    main()
