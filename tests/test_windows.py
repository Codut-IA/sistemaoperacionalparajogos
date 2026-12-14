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


def exemplo(ext):
    conteudo = bytearray(512)
    assinatura = windows.TIPOS[ext]
    conteudo[:len(assinatura)] = assinatura
    if ext == ".exe":
        conteudo[60] = 128
        conteudo[128:134] = b"PE\0\0\x64\x86"
    else:
        conteudo[28:30] = b"\xfe\xff"
    return bytes(conteudo)


class ProgramasWindows(unittest.TestCase):
    def test_pacotes_debian_preservam_instalador_e_atalho(self):
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            for ext in windows.TIPOS:
                with self.subTest(ext=ext):
                    origem = pasta / ("Teste 100% 'ação' $x" + ext)
                    conteudo = exemplo(ext)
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
            origem.write_bytes(exemplo(".exe"))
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

    def test_conjunto_inclui_apenas_anexos_escolhidos(self):
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            programa = pasta / "Instalação 1.MSI"
            programa.write_bytes(exemplo(".msi"))
            cab = pasta / "teste.CAB"
            cab.write_bytes(b"dados")
            outro = pasta / "privado.bin"
            outro.write_bytes(b"outro")
            with patch.object(windows, "escolher", return_value="1"):
                self.assertEqual(windows.escolher_anexos(programa), [cab])
            with patch.object(windows, "escolher", return_value=None):
                self.assertIsNone(windows.escolher_anexos(programa))
            deb = pasta / "instalar.deb"
            windows.empacotar(programa, deb, [cab])
            extraido = pasta / "extraido"
            subprocess.run(["dpkg-deb", "-x", deb, extraido], check=True)
            base = extraido / "opt/codut-windows"
            with patch.object(windows, "CONJUNTOS", base):
                arquivo, anexos = windows.arquivos_do_pacote(next(base.iterdir()).name)
                self.assertEqual(arquivo.read_bytes(), programa.read_bytes())
                self.assertEqual([a.name for a in anexos], [cab.name])
                self.assertFalse((arquivo.parent / outro.name).exists())
                with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0)), \
                        patch.object(os, "execlp") as executar:
                    windows.abrir(arquivo, anexos)
                    executar.assert_called_once_with("flatpak", "flatpak", "run",
                        f"--filesystem={arquivo}:ro", f"--filesystem={anexos[0]}:ro",
                        "com.usebottles.bottles", "-e", str(arquivo))
            link = pasta / "atalho.bin"
            link.symlink_to(outro)
            for anexos in [[link], [cab, cab], [deb], [pasta.parent / cab.name]]:
                with self.subTest(anexos=anexos), self.assertRaises(ValueError):
                    windows.empacotar(programa, deb, anexos)

    def test_abrir_exe_filtra_arquivos_vizinhos_antes_do_bottles(self):
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            jogo = pasta / "Jogo.exe"
            jogo.write_bytes(exemplo(".exe"))
            (pasta / "pasta.CAB").mkdir()
            (pasta / "pasta.CAB/oculto.bin").touch()
            (pasta / "link.BIN").symlink_to(jogo)
            (pasta / "ausente.cab").symlink_to(pasta / "ausente")
            (pasta / "jogo.pak").touch()
            (pasta / ".cab").touch()
            with patch.object(sys, "argv", ["windows.py", str(jogo)]), \
                    patch.object(os, "geteuid", return_value=1000), \
                    patch.object(windows, "escolher") as dialogo, \
                    patch.object(windows, "executar_flatpak") as abrir:
                windows.main()
                dialogo.assert_not_called()
                abrir.assert_called_once_with("bottles", jogo)
                incluir = pasta / "Dados 1.cAb"
                (pasta / "parte.BiN").touch()
                incluir.touch()
                dialogo.return_value = "0"
                windows.main()
                args = dialogo.call_args.args
                self.assertEqual(args[args.index("--") + 1:],
                                 ("FALSE", "0", incluir.name, "FALSE", "1", "parte.BiN"))
                abrir.assert_called_with("bottles", jogo, [incluir])

    def test_cabecalhos_incompletos_e_lista_com_pacote_quebrado(self):
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            for ext, assinatura in windows.TIPOS.items():
                arquivo = pasta / ("teste" + ext)
                arquivo.write_bytes(assinatura)
                with self.assertRaises(ValueError):
                    windows.validar(arquivo)
            (pasta / "codut-win-quebrado").mkdir()
            valido = pasta / ("codut-win-programa-" + "a" * 16)
            valido.mkdir()
            (valido / "ok.exe").write_bytes(exemplo(".exe"))
            with patch.object(windows, "PACOTES", pasta), patch.object(subprocess, "run"), \
                    patch.object(windows, "escolher", return_value=valido.name) as escolha:
                self.assertEqual(windows.escolher_instalado(), valido.name)
                self.assertEqual(escolha.call_args.args[-2:], (valido.name, "ok.exe"))
