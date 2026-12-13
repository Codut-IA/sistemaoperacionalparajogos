# Codut Jogos

Desktop de jogos baseado no Debian 13 amd64. Openbox gerencia as janelas, o tint2 mostra os aplicativos abertos e o PCManFM cuida dos arquivos e dos ícones. O tema Codut Noite usa grafite, violeta e verde-água na barra, nos menus e nas bordas das janelas. O papel de parede é uma imagem estática renderizada uma vez durante a instalação. A sessão abre sem iniciar Steam, Spotify, Discord ou Roblox.

![Área de trabalho Codut Noite com o menu Iniciar aberto no Debian 13](docs/codut-noite.jpg)

## Atualizar o sistema que já está no SSD

No **Debian**, entre no console com **Ctrl + Alt + F3** e faça login na sua conta. Na primeira atualização de uma instalação antiga, execute os comandos a seguir. Use uma pasta livre para a cópia.

```sh
sudo apt-get update
sudo apt-get install -y git
git clone --depth=1 https://github.com/Codut-IA/sistemaoperacionalparajogos.git "$HOME/codut-atualizacao"
sudo sh "$HOME/codut-atualizacao/linux/instalar.sh"
```

Se você definiu uma senha para root ao instalar o Debian e a sua conta não usa sudo, entre com `su -` e execute a instalação como root, passando o caminho completo do script da sua conta. Ao terminar, salve a partida e reinicie o Debian ou finalize a sessão gráfica. Em versões seguintes, use **Iniciar → Atualizar pelo GitHub**, ou `sudo codut-atualizar`. No menu, se o sudo recusar a autorização, você pode confirmar o uso da senha de root do Debian. Pelo console, execute `su -c /usr/local/sbin/codut-atualizar` e informe a senha de root do Debian. O atualizador consulta a branch `main`, aplica a revisão e informa o commit instalado. A atualização de software usa o Linux já instalado no SSD.

Para uma instalação nova em dual boot, siga o [guia do pendrive](LEIA-PRIMEIRO.md).

## Usar a área de trabalho

| Ação | Onde encontrar |
| --- | --- |
| Abrir, minimizar ou restaurar uma janela | Clique no programa na barra inferior. **Alt + Tab** alterna entre as janelas. |
| Procurar arquivos | **Super + E** ou **Arquivos**. Abra pastas, copie, renomeie e use **Abrir com** para escolher um aplicativo. |
| Mostrar o desktop ou o menu | **Super + D** mostra o desktop. **Super + Espaço** abre Iniciar. Super é a tecla com o logotipo do Windows. |
| Abrir um jogo | Clique em **Steam** ou **Uncharted**. **Iniciar → Abrir jogo** aceita AppImage, executáveis Linux e atalhos de aplicativos. Para jogos de Windows, adicione-os à Steam e escolha o Proton nas opções de compatibilidade. |
| Tela cheia ou fechar | **Alt + Enter** alterna tela cheia. **Alt + F4** fecha a janela ativa. |
| Ouvir música e conversar | Em **Iniciar → Aplicativos**, **Spotify** e **Discord** oferecem instalar o Flatpak na primeira abertura. O instalador mostra o progresso. |
| Jogar Roblox | **Roblox** usa o Sober pelo Flathub. É uma integração comunitária do Player para Linux. [Compatibilidade do Sober](https://vinegarhq.org/Sober/Installation.html) |
| Voltar à tela de entrada do Windows | Salve o jogo e selecione **Iniciar → Voltar ao Windows**. |

## Programas Windows e Chrome

- **Iniciar → Aplicativos → Google Chrome** abre o Chrome para Linux. Se o pacote oficial já estiver instalado, o atalho usa essa instalação. Caso contrário, oferece o pacote comunitário do [Flathub](https://flathub.org/apps/com.google.Chrome).
- **Iniciar → Programas Windows → Bottles** oferece a instalação do [Bottles](https://docs.usebottles.com/getting-started/installation) na sua conta. Na primeira abertura, conclua a configuração, clique em **+**, dê um nome ao ambiente e escolha **Application / Aplicativo**. É possível criar ambientes separados para programas com dependências diferentes.
- **Abrir EXE ou MSI** permite escolher um instalador ou executável portátil e o ambiente em que ele vai rodar. Também funciona por **Arquivos → Abrir com → Codut Windows**. Se a primeira abertura mostrar o assistente do Bottles, conclua a configuração e selecione o instalador de novo. Depois de instalar, abra **Bottles → seu ambiente → Programas**. Se o aplicativo não tiver criado um atalho, use a opção do Bottles para adicionar o executável instalado. [Programas no Bottles](https://docs.usebottles.com/bottles/programs)
- **Criar pacote Debian** gera um `.deb` para o Codut Jogos a partir de um único `.exe` ou `.msi` autossuficiente. Escolha o instalador e onde salvar. O pacote inclui o arquivo original e uma entrada Linux que o abre via Bottles. O empacotamento preserva o binário Windows. A compatibilidade depende do Wine e das dependências de cada aplicativo. Para instaladores com arquivos auxiliares como `.cab` ou `.bin`, copie o conjunto para o disco C: do ambiente e abra o instalador dentro do Bottles.
- Para usar um pacote gerado, instale o `.deb` no Codut como administrador com `apt install /caminho/arquivo.deb`, substituindo o caminho pelo arquivo salvo. Na conta de jogos, abra **Iniciar → Programas Windows → Instaladores empacotados**, selecione o instalador e siga o assistente. O Debian instala os arquivos, e o instalador Windows só roda quando a conta de jogos o abre. Remover o pacote pelo APT remove essa cópia do instalador. Os programas e dados do ambiente são gerenciados pelo Bottles.

Chrome e Bottles só são instalados ou iniciados quando solicitados. Na primeira instalação, o Flatpak informa quais componentes serão baixados. Para jogos já configurados na Steam, continue usando o Proton pela biblioteca.

## Quando a Steam instala e não abre

O atalho **Steam** abre primeiro o cliente nativo em modo de biblioteca para completar a atualização e o login. **Iniciar → Opções da Steam → Abrir Big Picture** solicita a interface para controle. O instalador inclui as bibliotecas de 32 e 64 bits, o driver Mesa/Vulkan, X11, D-Bus e os diálogos do primeiro acesso.

Se o cliente fechar ou ficar sem janela, abra **Iniciar → Opções da Steam → Diagnóstico da Steam**. O relatório mostra bibliotecas, conexão à sessão gráfica, renderizador e o fim do log em `~/.local/state/codut-jogos/steam.log`. Na Vega 8, um renderizador identificado como **llvmpipe** indica renderização por software. Para experimentar o cliente com as bibliotecas empacotadas pelo Flathub, escolha **Steam alternativa (Flatpak)**. O cliente alternativo usa um perfil separado e pode exigir uma nova configuração da biblioteca de jogos. [Steam no Debian](https://wiki.debian.org/Steam/)

O desktop utiliza eventos do X11 para acompanhar as janelas. O menu encerra seu processo ao fechar, e o relógio mostra a hora por minuto. FPS, memória e uso de CPU no hardware real precisam ser medidos na instalação em uso.
