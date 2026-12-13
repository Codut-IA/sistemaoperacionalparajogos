import importlib.util
import os
from pathlib import Path
import subprocess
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
    def test_resultados_do_cliente_e_repasse_dos_argumentos(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            for nome, corpo in {"zenity": "exit 0", "pgrep": 'exit "$EXISTENTE"',
                                "cliente de teste": 'echo "$1: saída do cliente" >&2; exit "$CLIENTE"'}.items():
                script = state / nome
                script.write_text("#!/bin/sh\n" + corpo + "\n")
                script.chmod(0o755)
            env = dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"], XDG_STATE_HOME=tmp, DISPLAY=":teste")
            entrada = "import steam; steam.comando = lambda modo: ['cliente de teste', '-gamepadui']; steam.main('bigpicture')"
            for cliente, existente, esperado, aviso in [(17, 1, 1, "código 17"), (0, 1, 1, "antes de abrir"), (0, 0, 0, "")]:
                with self.subTest(cliente=cliente, existente=existente):
                    r = subprocess.run([sys.executable, "-c", entrada], cwd=LINUX,
                                       env=dict(env, CLIENTE=str(cliente), EXISTENTE=str(existente)),
                                       capture_output=True, text=True, timeout=10)
                    self.assertEqual(r.returncode, esperado, r.stderr)
                    self.assertIn(aviso, r.stderr)
                    self.assertIn("-gamepadui: saída do cliente", (state / "codut-jogos/steam.log").read_text())

    def test_atalhos_e_menu_usam_acoes_existentes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "icons").mkdir()
            for chave in aplicativos.APPS:
                (root / "icons" / f"{chave}.svg").touch()
            with patch.object(aplicativos, "BASE", root):
                aplicativos.instalar_entradas(root / "apps")
            for chave in aplicativos.APPS:
                texto = (root / "apps" / f"codut-{chave}.desktop").read_text(encoding="utf-8")
                self.assertIn(f"Exec={aplicativos.BIN} {chave}\n", texto)
                self.assertTrue((LINUX / "icons" / f"{chave}.svg").exists())
            menu = (root / "menu.csv").read_text(encoding="utf-8")
            for linha in menu.splitlines():
                if linha.startswith("^"):
                    continue
                _, comando, icone = linha.split(",")
                self.assertTrue((LINUX / "icons" / Path(icone).name).is_file(), linha)
                if comando.startswith(aplicativos.BIN + " "):
                    acao = comando.removeprefix(aplicativos.BIN + " ")
                    self.assertEqual(aplicativos.ler_acao([acao]), acao)
                if comando.startswith("^checkout("):
                    self.assertIn(comando.replace("^checkout(", "^tag("), menu.splitlines())
            for acao in ["abrir-jogo", "steam-alternativa", "diagnostico", "atualizar", "voltar"]:
                self.assertIn(f"{aplicativos.BIN} {acao},", menu)

    def test_atalho_ajuda_e_argumentos_invalidos(self):
        self.assertEqual(aplicativos.ler_acao(["--", "steam"]), "steam")
        for argumentos, esperado in [(["--help"], 0), ([], 2), (["inexistente"], 2), (["steam", "extra"], 2)]:
            with self.subTest(argumentos=argumentos):
                r = subprocess.run([sys.executable, LINUX / "aplicativos.py", *argumentos],
                                   capture_output=True, text=True, timeout=5)
                self.assertEqual(r.returncode, esperado)
                self.assertIn("roblox", r.stderr if esperado else r.stdout)

    @unittest.skipIf(os.name == "nt", "Exercita o terminal Debian")
    def test_atualizar_pelo_menu(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for nome, corpo in {
                "sudo": 'echo "sudo $*" >> "$REGISTRO"\n'
                        'if [ "$1" = -l ]; then exit "$LISTAR"; fi\nexit "$RESULTADO"',
                "su": 'echo "su $*" >> "$REGISTRO"\nexit "$RESULTADO"',
            }.items():
                cmd = root / nome
                cmd.write_text("#!/bin/sh\n" + corpo + "\n")
                cmd.chmod(0o755)
            registro = root / "chamadas"
            alvo = "/usr/local/sbin/codut-atualizar"
            for listar, resposta, resultado, esperado, chamadas in [
                (0, "\n", 0, 0, [f"sudo {alvo}"]),
                (0, "\n", 7, 7, [f"sudo {alvo}"]),
                (1, "s\n\n", 0, 0, [f"su -c {alvo}"]),
                (1, "\n", 0, 1, []),
            ]:
                with self.subTest(listar=listar, resposta=resposta, resultado=resultado):
                    registro.write_text("")
                    env = dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"],
                               REGISTRO=str(registro), LISTAR=str(listar), RESULTADO=str(resultado))
                    r = subprocess.run(["sh", LINUX / "atualizar-terminal.sh"], input=resposta,
                                       capture_output=True, text=True, env=env, timeout=5)
                    self.assertEqual(r.returncode, esperado)
                    self.assertEqual(registro.read_text().splitlines(), [f"sudo -l {alvo}", *chamadas])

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
