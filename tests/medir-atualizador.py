"""Linux: python3 tests/medir-atualizador.py ../checkout-anterior ."""
import argparse
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile


# Mesmo ls-remote da tarefa diária, usando uma main local já instalada.
SONDA = """
import resource, sys, time
inicio = time.process_time_ns()
import atualizar
from pathlib import Path
atualizar.URL = sys.argv[1]
atualizar.ESTADO = Path(sys.argv[2])
atualizar.atualizar("preparar")
cpu = (time.process_time_ns() - inicio) / 1e6
git = resource.getrusage(resource.RUSAGE_CHILDREN)
rss = next(linha.split()[1] for linha in Path("/proc/self/status").read_text().splitlines()
           if linha.startswith("VmRSS:"))
print(cpu + 1000 * (git.ru_utime + git.ru_stime), rss)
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
        repo = Path(tmp) / "origem"
        estado = Path(tmp) / "estado"
        estado.mkdir()
        subprocess.run(["git", "init", "-q", "-b", "main", repo], check=True)
        subprocess.run(["git", "-c", "user.name=Teste", "-c", "user.email=teste@example.org",
                        "-C", repo, "commit", "-qm", "base", "--allow-empty"], check=True)
        rev = subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"])
        (estado / "revisao").write_bytes(rev)
        for i in range(args.amostras + 1):
            for pasta in (reversed(pastas) if i % 2 else pastas):
                saida = subprocess.check_output([sys.executable, "-c", SONDA, repo.as_uri(), estado],
                                                cwd=pasta / "linux", text=True)
                if i:
                    medidas[pasta].append(tuple(map(float, saida.splitlines()[-1].split())))
    for pasta, valores in medidas.items():
        cpu, rss = map(statistics.median, zip(*valores))
        print(f"{pasta.name} | mediana de {len(valores)} | CPU da verificação com Git {cpu:.2f} ms | "
              f"RSS do atualizador ao concluir a consulta {rss:.0f} KiB")


if __name__ == "__main__":
    main()
