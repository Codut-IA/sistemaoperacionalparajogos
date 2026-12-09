import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

LINUX = Path(__file__).resolve().parents[1] / "linux"
sys.path.insert(0, str(LINUX))
import aplicativos

spec = importlib.util.spec_from_file_location("codut_steam", LINUX / "steam.py")
steam = importlib.util.module_from_spec(spec)
spec.loader.exec_module(steam)


class Desktop(unittest.TestCase):
    def test_steam_bootstrap_without_uri(self):
        with patch.object(steam.os, "access", return_value=True):
            self.assertEqual(steam.comando("steam"), ["/usr/games/steam"])
            self.assertEqual(steam.comando("bigpicture"), ["/usr/games/steam", "-gamepadui"])
        with patch.object(steam.os, "access", return_value=False), patch.object(steam.shutil, "which", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "ausente"):
                steam.comando("steam")

    @unittest.skipIf(os.name == "nt", "Exercita processos Linux")
    def test_cliente_que_falha_deixa_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            log = state / "steam.log"
            with patch.dict(os.environ, DISPLAY=":88"), patch.object(steam, "STATE", state), patch.object(steam, "LOG", log), patch.object(steam, "comando", return_value=["sh", "-c", "echo erro-do-cliente >&2; exit 17"]):
                with self.assertRaisesRegex(RuntimeError, "17"):
                    steam.lancar("steam")
                self.assertIn("erro-do-cliente", log.read_text())

    def test_atalhos_e_menu_usam_acoes_existentes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(aplicativos, "BASE", root):
                aplicativos.instalar_entradas(root / "apps")
            for chave in aplicativos.APPS:
                texto = (root / "apps" / f"codut-{chave}.desktop").read_text(encoding="utf-8")
                self.assertIn(f"Exec={aplicativos.BIN} {chave}\n", texto)
                self.assertTrue((LINUX / "icons" / f"{chave}.svg").exists())
            menu = (root / "menu.csv").read_text(encoding="utf-8")
            for acao in ["abrir-jogo", "steam-alternativa", "diagnostico", "atualizar", "voltar"]:
                self.assertIn(f"{aplicativos.BIN} {acao},", menu)

    def test_cancelar_app_opcional(self):
        with patch.object(aplicativos.subprocess, "run") as run, patch.object(aplicativos, "pergunta", return_value=False), patch.object(aplicativos.os, "execlp") as launch:
            run.return_value.returncode = 1
            aplicativos.executar_flatpak("roblox")
            self.assertEqual(run.call_count, 1)
            launch.assert_not_called()

    def test_recursos_e_atalhos_do_teclado(self):
        for f in [LINUX / "fundo.svg", *(LINUX / "icons").glob("*.svg")]:
            ElementTree.parse(f)
        teclas = {e.get("key") for e in ElementTree.parse(LINUX / "openbox.xml").iter() if e.tag.endswith("keybind")}
        self.assertTrue({"W-e", "W-space", "A-F4", "A-Return", "A-Tab"}.issubset(teclas))


if __name__ == "__main__":
    unittest.main()
