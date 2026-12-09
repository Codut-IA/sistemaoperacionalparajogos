# Codut Jogos

O kit instala um segundo sistema com Debian 13 amd64 e desktop Codut. O Windows encerra durante o uso dos jogos. Para atualizar uma instalação existente, siga o README do repositório.

## 1. Confira o espaço no seu PC

Extraia todo o ZIP no Windows e abra **Verificar.cmd**. Aceite o pedido de administrador para ler o layout do SSD. Esse comando só consulta o disco. Ele mostra o espaço dentro do C:, o maior espaço já não alocado, o limite de redução informado pelo Windows e a situação do BitLocker.

Planeje espaço para Debian, Steam, runtimes Flatpak e caches. A coleção pode usar os dados já presentes na partição Windows montada para leitura. Os jogos instalados pela Steam precisam de espaço adicional.

Confira se o disco usa **GPT**. O modo de inicialização suportado é **UEFI**. Faça backup dos arquivos importantes antes de alterar partições. Se o verificador mostrar o C: criptografado pelo BitLocker, inclusive com a proteção suspensa, pare nesta etapa. A integração fornecida lê NTFS sem criptografia. Guarde a chave de recuperação em local privado e defina primeiro como disponibilizar a pasta do jogo ao Linux.

Se já houver espaço não alocado suficiente no SSD, use esse espaço. Se precisar reduzir o C:, abra **Win + R**, digite `diskmgmt.msc` e escolha **Diminuir volume** no C:. O Windows apresenta esse valor em MB. Deixe o resultado como **Não alocado**. Anote o número do disco e os tamanhos. [Guia da Microsoft](https://learn.microsoft.com/windows-server/storage/disk-management/shrink-a-basic-volume)

## 2. Prepare o pendrive

1. Baixe a imagem **Debian 13 netinst amd64** e o **Rufus**. Compare o SHA-512 da ISO com o publicado no mesmo diretório do Debian. No PowerShell você pode usar `Get-FileHash "CAMINHO-DA-ISO" -Algorithm SHA512`. [Debian](https://www.debian.org/distrib/netinst) · [Rufus](https://rufus.ie/pt_BR/)
2. Ligue um pendrive que você possa apagar. No Rufus, confira o dispositivo escolhido, selecione a ISO e use **GPT / UEFI** e **modo ISO** quando oferecido. O Rufus apaga o pendrive selecionado.
3. Quando a gravação acabar, feche o Rufus. Abra **Preparar-pendrive.cmd** deste pacote e informe a letra do pendrive. Ele copia o ambiente e acrescenta uma opção ao menu do instalador. O comando aceita uma mídia Debian 13 netinst identificada em um disco USB. O pendrive precisa continuar gravável.
4. Salve os documentos abertos, **reinicie** o Windows e escolha o pendrive **UEFI** no menu de boot do PC. Selecione **Instalar Codut Jogos - particoes manuais**. Use uma conexão de internet durante a instalação e escolha um espelho de pacotes Debian.

## 3. Instale lado a lado

1. Crie a sua conta normal do Debian durante a instalação. Essa primeira conta entrará automaticamente no painel de jogos.
2. Na tela de particionamento, escolha **Manual**. Identifique o SSD pelo tamanho e use **somente o espaço livre/não alocado** que você reservou. Crie ali a nova partição **ext4**, com ponto de montagem **/**.
3. Use a partição EFI existente **sem formatá-la**. Mantenha intactas as partições do Windows, de recuperação e MSR. Se o instalador perguntar sobre a ausência de swap, é possível continuar e decidir isso depois. Revise o resumo antes de confirmar. Apenas a nova partição ext4 deve estar marcada para formatação. Evite qualquer opção de usar o disco inteiro. [Instalação multiboot do Debian](https://www.debian.org/releases/trixie/amd64/ch03s05.en.html)
4. Deixe o instalador concluir e retire o pendrive quando solicitado. Se necessário, selecione **debian** no menu UEFI na primeira entrada. Para que o PC normalmente ligue no Windows, coloque **Windows Boot Manager** em primeiro no menu de ordem de boot do firmware após a instalação.

O perfil personalizado instala os pacotes e o painel no fim da instalação. Se esse passo mostrar erro de espelho ou de conexão, corrija a conexão antes de repetir. A cópia dos arquivos de configuração fica em `/opt/codut-instalador`. Em um Debian já instalado, você pode entrar num console com **Ctrl + Alt + F3**, iniciar sua sessão e executar como administrador `sudo sh /opt/codut-instalador/instalar.sh` para concluir. Se escolheu senha para root e sua conta não tem sudo, use `su -` e depois `sh /opt/codut-instalador/instalar.sh`. Reinicie o Debian depois de uma instalação manual.

## 4. Entre e saia do ambiente

Abra **Entrar-nos-jogos.cmd** no Windows e confirme com **JOGAR**. No Debian, abra o menu **Iniciar → Voltar ao Windows** para escolher o Windows Boot Manager na próxima inicialização. Se o firmware tiver mais de uma entrada correspondente, escolha o sistema manualmente no menu de boot do PC.

No primeiro acesso ao Uncharted, escolha **Jogos/Uncharted/Game** na aba **Game** do launcher. Os dados vêm da pasta Game na instalação Windows compatível e o Linux mantém saves e cache na conta local. Consulte os atalhos do desktop, o diagnóstico da Steam e o procedimento de atualização no [README](README.md).
