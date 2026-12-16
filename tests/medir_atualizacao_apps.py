"""Linux: python3 tests/medir_atualizacao_apps.py ../checkout-anterior ."""
import argparse
from pathlib import Path

from test_atualizacao import SOBER, medir_tarefa_flatpak


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkouts", type=Path, nargs="+")
    for checkout in parser.parse_args().checkouts:
        for inicio in ("login", "info:" + SOBER, "update:" + SOBER, "ocioso"):
            chamadas, marcou, retomada = medir_tarefa_flatpak(checkout.resolve(), "wineserver64", inicio)
            atualizacoes = sum(linha.startswith("update ") for linha in chamadas)
            print(f"{checkout.resolve().name} | {inicio} | chamadas Flatpak {len(chamadas)} | "
                  f"atualizações iniciadas {atualizacoes} | dia concluído {marcou} | "
                  f"chamadas no próximo login {len(retomada)}")
