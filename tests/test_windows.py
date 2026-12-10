import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

LINUX = Path(__file__).resolve().parents[1] / "linux"
sys.path.insert(0, str(LINUX))
import aplicativos
import windows


class ProgramasWindows(unittest.TestCase):
    def test_pacotes_debian_preservam_instalador_e_atalho(self):
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            for ext, cabecalho in windows.TIPOS.items():
                with self.subTest(ext=ext):
                    origem = pasta / ("Teste 100% 'ação' $x" + ext)
                    conteudo = cabecalho + bytes(range(256))
                    origem.write_bytes(conteudo)
                    saida = origem.with_suffix(".deb")
                    windows.empacotar(origem, saida)
                    pacote = subprocess.check_output(["dpkg-deb", "-f", str(saida), "Package"], text=True).strip()
                    extraido = pasta / pacote
                    subprocess.run(["dpkg-deb", "-R", str(saida), str(extraido)], check=True)
                    self.assertEqual([f.name for f in (extraido / "DEBIAN").iterdir()], ["control"])
                    with patch.object(windows, "PACOTES", extraido / "usr/share/codut-windows"):
                        copia = windows.instalador_do_pacote(pacote)
                        self.assertEqual(copia.name, origem.name)
                        self.assertEqual(copia.read_bytes(), conteudo)
                        self.assertEqual(copia.stat().st_mode & 0o777, 0o644)
                    atalho = extraido / f"usr/share/applications/{pacote}.desktop"
                    subprocess.run(["desktop-file-validate", str(atalho)], check=True)
                    self.assertIn(f"Exec={windows.LAUNCHER} --pacote {pacote}\n", atalho.read_text())
                    origem.write_bytes(b"quebrado")
                    with self.assertRaises(ValueError):
                        windows.empacotar(origem, saida)
                    self.assertEqual(subprocess.check_output(["dpkg-deb", "-f", str(saida), "Package"],
                                                             text=True).strip(), pacote)

    def test_falha_ao_construir_preserva_saida_e_limpa_temporarios(self):
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            origem, saida = pasta / "setup.exe", pasta / "setup.deb"
            origem.write_bytes(b"MZteste")
            saida.write_bytes(b"pacote anterior")
            with patch.object(subprocess, "run", side_effect=OSError("disco cheio")), self.assertRaises(OSError):
                windows.empacotar(origem, saida)
            self.assertEqual(saida.read_bytes(), b"pacote anterior")
            self.assertEqual(set(pasta.iterdir()), {origem, saida})

    def test_flatpak_recebe_apenas_o_arquivo_selecionado(self):
        arquivo = Path("/tmp/Jogos do usuário/Programa's installer.MSI")
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0)), \
                patch.object(os, "execlp") as executar:
            aplicativos.executar_flatpak("bottles", arquivo)
            executar.assert_called_once_with("flatpak", "flatpak", "run", "--file-forwarding",
                                            "com.usebottles.bottles", "-e", "@@", str(arquivo), "@@")

    def test_chrome_reaproveita_pacote_nativo_e_oferece_flatpak(self):
        with patch.object(os, "access", return_value=True), patch.object(os, "execl", side_effect=SystemExit), \
                self.assertRaises(SystemExit):
            aplicativos.iniciar("chrome")
        with patch.object(os, "access", return_value=False), patch.object(aplicativos, "executar_flatpak") as abrir:
            aplicativos.iniciar("chrome")
            abrir.assert_called_once_with("chrome")

    def test_cancelamento_do_seletor_e_do_download(self):
        with patch.object(os, "geteuid", return_value=1000), patch.object(sys, "argv", ["windows.py"]), \
                patch.object(windows, "escolher", return_value=None), patch.object(windows, "executar_flatpak") as abrir:
            windows.main()
            abrir.assert_not_called()
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 1)) as run, \
                patch.object(aplicativos, "pergunta", return_value=False), patch.object(os, "execlp") as executar:
            aplicativos.executar_flatpak("bottles", Path("/tmp/exemplo.exe"))
            self.assertEqual(run.call_count, 1)
            executar.assert_not_called()

    def test_menu_e_abrir_com(self):
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            with patch.object(aplicativos, "BASE", pasta):
                aplicativos.instalar_entradas(pasta / "apps")
            menu = (pasta / "menu.csv").read_text()
            for acao in (" chrome,", " bottles,", "windows.py,", "windows.py --empacotar,", "windows.py --instalados,"):
                self.assertIn(acao, menu)
            entrada = pasta / "apps/codut-windows.desktop"
            subprocess.run(["desktop-file-validate", str(entrada)], check=True)
            self.assertIn("windows.py %f\n", entrada.read_text())
            self.assertIn("application/x-msi;", entrada.read_text())
            self.assertIn("application/x-msdownload;", entrada.read_text())
        with self.assertRaises(ValueError):
            windows.instalador_do_pacote("../fora")
