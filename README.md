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

### Atualizações automáticas

Depois de instalar esta versão pelo menu ou pelo console, o Debian ativa o temporizador diário `codut-atualizar.timer`. Se o computador estiver desligado à meia-noite, a próxima ativação recupera a verificação perdida. O sistema consulta a `main` deste repositório e só prepara a revisão exata que passou no fluxo **Desktop Debian 13** do GitHub Actions. A próxima inicialização do Debian aplica o kit antes da área de trabalho. Salve os jogos e reinicie quando quiser usar a versão nova.

A atualização automática confia no código publicado neste repositório e instala o kit como administrador. Mudanças na lista de pacotes do Debian exigem **Iniciar → Atualizar pelo GitHub**. A verificação manual continua disponível a qualquer momento. Para consultar a revisão aplicada e o histórico, execute os comandos abaixo.

```sh
cat /var/lib/codut-jogos/revisao
systemctl list-timers codut-atualizar.timer
journalctl -u codut-atualizar.service -u codut-aplicar.service -n 30 --no-pager
```

Ao entrar no Codut, uma tarefa de baixa prioridade verifica o Sober e o Bottles instalados por Flatpak **na sua conta**, uma vez por dia após uma verificação bem-sucedida. Ela procura clientes de jogo ativos, incluindo o servidor do Wine de 32 e 64 bits, ao começar e antes de cada atualização. Se detectar um deles, adia o trabalho restante para o próximo login. Uma atualização já iniciada termina normalmente. Para consultar o resultado, use `journalctl --user -u codut-aplicativos.service -n 30 --no-pager`.

Para pausar as verificações e a aplicação automática, execute `su -c 'touch /etc/codut-sem-atualizacao-automatica'`. Para retomar, use `su -c 'rm -f /etc/codut-sem-atualizacao-automatica'` e reinicie o Debian. O menu de atualização manual continua disponível.

## Usar a área de trabalho

| Ação | Onde encontrar |
| --- | --- |
| Abrir, minimizar ou restaurar uma janela | Clique no programa na barra inferior. **Alt + Tab** alterna entre as janelas. |
| Procurar arquivos | **Super + E** ou **Arquivos**. Abra pastas, copie, renomeie e use **Abrir com** para escolher um aplicativo. |
| Mostrar o desktop ou o menu | **Super + D** mostra o desktop. **Super + Espaço** abre Iniciar. Super é a tecla com o logotipo do Windows. |
| Abrir um jogo | Clique em **Steam** ou **Uncharted**. **Iniciar → Abrir jogo** aceita AppImage, executáveis Linux, atalhos de aplicativos e arquivos EXE ou MSI pelo Codut Windows. Para jogos de Windows, adicione-os à Steam e escolha o Proton nas opções de compatibilidade. |
| Tela cheia ou fechar | **Alt + Enter** alterna tela cheia. **Alt + F4** fecha a janela ativa. |
| Ouvir música e conversar | Em **Iniciar → Aplicativos**, **Spotify** e **Discord** oferecem instalar o Flatpak na primeira abertura. O instalador mostra o progresso. |
| Jogar Roblox | **Roblox** usa o Sober pelo Flathub. É uma integração comunitária do Player para Linux. [Compatibilidade do Sober](https://vinegarhq.org/Sober/Installation.html) |
| Voltar à tela de entrada do Windows | Salve o jogo e selecione **Iniciar → Voltar ao Windows**. |

## Roblox pelo Sober

Abra **Iniciar → Roblox** e confirme a instalação do Sober. Dentro do Sober mantenha a opção **Automatic** para baixar o Roblox Player. Para verificar uma instalação antiga, feche o jogo e escolha **Iniciar → Aplicativos → Atualizar Roblox (Sober)**. O instalador tenta novamente uma vez se houver falha e mantém o erro visível. O download do Player acontece dentro do Sober.

- Instalação do Flatpak — `~/.local/state/codut-jogos/flatpak-org.vinegarhq.Sober.log`.
- Abertura do cliente — `~/.local/state/codut-jogos/roblox.log`.
- Problemas no Player — [diagnóstico do Sober](https://vinegarhq.org/Sober/Troubleshooting.html).

## Programas Windows e Chrome

- **Iniciar → Aplicativos → Google Chrome** abre o Chrome para Linux. Se o pacote oficial já estiver instalado, o atalho usa essa instalação. Caso contrário, oferece o pacote comunitário do [Flathub](https://flathub.org/apps/com.google.Chrome).
- **Iniciar → Programas Windows → Bottles** oferece a instalação do [Bottles](https://docs.usebottles.com/getting-started/installation) na sua conta. Na primeira abertura, conclua a configuração, clique em **+**, dê um nome ao ambiente e escolha **Application / Aplicativo**. É possível criar ambientes separados para programas com dependências diferentes.
- **Abrir EXE ou MSI** permite escolher um instalador ou executável portátil e o ambiente em que ele vai rodar. Também funciona por **Arquivos → Abrir com → Codut Windows**. Se a primeira abertura mostrar o assistente do Bottles, conclua a configuração e selecione o instalador de novo. Depois de instalar, abra **Bottles → seu ambiente → Programas**. Se o aplicativo não tiver criado um atalho, use a opção do Bottles para adicionar o executável instalado. [Programas no Bottles](https://docs.usebottles.com/bottles/programs)
- **Criar pacote Debian** reúne um EXE ou MSI e os arquivos auxiliares selecionados em um `.deb`. O atalho instalado executa o programa original pelo Bottles. A compatibilidade depende do Wine e das bibliotecas do programa.
- Para instaladores divididos, coloque o EXE ou MSI e seus arquivos CAB ou BIN na mesma pasta. Marque os complementos necessários no seletor, tanto para abrir quanto para empacotar. Deixe a lista desmarcada para usar só o instalador. No modo com complementos, o Codut pede ao Flatpak acesso de leitura aos arquivos selecionados e preserva os nomes e a localização relativa. Se o programa precisar gravar na pasta de origem, copie o conjunto para o disco C: do ambiente do Bottles. Para evitar conflito de permissões com uma instância anterior, feche o Bottles antes de abrir um novo conjunto.
- Para usar um pacote gerado, instale o `.deb` no Codut como administrador com `apt install /caminho/arquivo.deb`, substituindo o caminho pelo arquivo salvo. Na conta de jogos, abra **Iniciar → Programas Windows → Instaladores empacotados**, selecione o instalador e siga o assistente. O Debian instala os arquivos, e o instalador Windows só roda quando a conta de jogos o abre. Remover o pacote pelo APT remove essa cópia do instalador. Os programas e dados do ambiente são gerenciados pelo Bottles.

Chrome e Bottles só são instalados ou iniciados quando solicitados. Na primeira instalação, o Flatpak informa quais componentes serão baixados. Para jogos já configurados na Steam, continue usando o Proton pela biblioteca.

## Quando a Steam instala e não abre

O atalho **Steam** abre primeiro o cliente nativo em modo de biblioteca para completar a atualização e o login. **Iniciar → Opções da Steam → Abrir Big Picture** solicita a interface para controle. O instalador inclui as bibliotecas de 32 e 64 bits, o driver Mesa/Vulkan, X11, D-Bus e os diálogos do primeiro acesso.

Se o cliente fechar ou ficar sem janela, abra **Iniciar → Opções da Steam → Diagnóstico da Steam**. O relatório mostra bibliotecas, conexão à sessão gráfica, renderizador e o fim do log em `~/.local/state/codut-jogos/steam.log`. Na Vega 8, um renderizador identificado como **llvmpipe** indica renderização por software. Para experimentar o cliente com as bibliotecas empacotadas pelo Flathub, escolha **Steam alternativa (Flatpak)**. O cliente alternativo usa um perfil separado e pode exigir uma nova configuração da biblioteca de jogos. [Steam no Debian](https://wiki.debian.org/Steam/)

O desktop utiliza eventos do X11 para acompanhar as janelas. O menu encerra seu processo ao fechar, e o relógio mostra a hora por minuto. FPS, memória e uso de CPU no hardware real precisam ser medidos na instalação em uso.
