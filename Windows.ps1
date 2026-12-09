param([ValidateSet('Verificar','Entrar','PrepararUSB')][string]$Acao = 'Verificar')
$ErrorActionPreference = 'Stop'
function Entrada-Debian([string]$lista) {
    $ids = @(foreach ($parte in ($lista -split '\r?\n\s*\r?\n')) {
        if ($parte -match '(?im)^\s*\S+\s+\\EFI\\debian\\(?:shimx64|grubx64)\.efi\s*$' -and
            $parte -match '(?im)^\s*\S+\s+(\{[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\})\s*$') { $Matches[1] }
    })
    if ($ids.Count -ne 1) { throw 'Nao identifiquei uma unica entrada UEFI do Debian. Use o menu de boot do PC.' }
    return $ids[0]
}
function Conferir {
    $letra = $env:SystemDrive.TrimEnd(':')
    $particao = Get-Partition -DriveLetter $letra
    $disco = Get-Disk -Number $particao.DiskNumber
    $volume = Get-Volume -DriveLetter $letra
    $limite = Get-PartitionSupportedSize -DriveLetter $letra
    Write-Host ('Disco {0} - {1}, {2:N1} GiB, {3}' -f $disco.Number,$disco.FriendlyName,($disco.Size / 1GB),$disco.PartitionStyle)
    Write-Host ('Livre dentro do C: {0:N1} GiB' -f ($volume.SizeRemaining / 1GB))
    Write-Host ('Quanto o Windows consegue reduzir hoje: {0:N1} GiB' -f (($particao.Size - $limite.SizeMin) / 1GB))
    Write-Host ('Maior espaco ja nao alocado: {0:N1} GiB' -f ($disco.LargestFreeExtent / 1GB))
    Get-Partition -DiskNumber $disco.Number | Format-Table PartitionNumber,DriveLetter,Type,@{n='GiB';e={[math]::Round($_.Size/1GB,2)}}
    try {
        $bl = Get-BitLockerVolume -MountPoint $env:SystemDrive
        Write-Host ('BitLocker no C: {0}, {1}% criptografado.' -f $bl.VolumeStatus,$bl.EncryptionPercentage)
    } catch { Write-Host 'Consulte o estado do BitLocker com manage-bde -status C:' }
    Write-Host 'A verificacao terminou. Nenhuma particao foi alterada.'
}
function Preparar-USB {
    $letra = (Read-Host 'Letra do pendrive que ja contem o Debian 13 netinst amd64 (exemplo E)').Trim().TrimEnd(':')
    if ($letra -notmatch '^[a-zA-Z]$') { throw 'Letra de unidade invalida.' }
    $p = Get-Partition -DriveLetter $letra
    $disco = Get-Disk -Number $p.DiskNumber
    if ($disco.BusType -ne 'USB' -or $disco.IsBoot -or $disco.IsSystem -or
        $p.DiskNumber -eq (Get-Partition -DriveLetter ($env:SystemDrive.TrimEnd(':'))).DiskNumber) {
        throw 'Selecione somente o pendrive USB preparado com a imagem Debian.'
    }
    $raiz = "$($letra):\"
    $info = Get-Content -LiteralPath (Join-Path $raiz '.disk\info') -Raw
    if ($info -notmatch '(?i)Debian.*13\.' -or $info -notmatch '(?i)amd64' -or $info -notmatch '(?i)NETINST') { throw 'A midia nao corresponde ao Debian 13 netinst amd64.' }
    foreach ($rel in 'install.amd\vmlinuz','install.amd\initrd.gz','boot\grub\grub.cfg') {
        if (!(Test-Path -LiteralPath (Join-Path $raiz $rel) -PathType Leaf)) { throw "Arquivo ausente no pendrive: $rel" }
    }
    $pasta = Join-Path $raiz 'codut'
    if ((Test-Path -LiteralPath $pasta) -and !(Test-Path -LiteralPath (Join-Path $pasta 'jogos.cfg'))) {
        throw 'Ja existe uma pasta codut de outra origem no pendrive.'
    }
    New-Item -ItemType Directory -Path $pasta -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'linux') -Destination $pasta -Recurse -Force
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'jogos.cfg') -Destination $pasta -Force
    $grub = Join-Path $raiz 'boot\grub\grub.cfg'
    $conteudo = [IO.File]::ReadAllText($grub)
    if (!$conteudo.Contains('codut/jogos.cfg')) {
        $salvo = Join-Path $pasta 'grub-original.cfg'
        if (!(Test-Path -LiteralPath $salvo)) { [IO.File]::Copy($grub,$salvo) }
        $entrada = @'
menuentry "Instalar Codut Jogos - particoes manuais" {
    linux /install.amd/vmlinuz priority=high file=/cdrom/codut/jogos.cfg ---
    initrd /install.amd/initrd.gz
}
'@
        # Preserva os indices e a entrada padrao do instalador. Esta opcao e escolhida manualmente.
        [IO.File]::AppendAllText($grub,("`n"+$entrada.Replace("`r","")+"`n"),(New-Object Text.UTF8Encoding($false)))
    }
    # Atualiza apenas o hash do menu modificado caso conste no manifesto da midia.
    $manifesto = Join-Path $raiz 'md5sum.txt'
    if (Test-Path -LiteralPath $manifesto) {
        $md5=(Get-FileHash -LiteralPath $grub -Algorithm MD5).Hash.ToLowerInvariant()
        $anterior=[IO.File]::ReadAllText($manifesto)
        $novo=[regex]::Replace($anterior,'(?im)^[0-9a-f]{32}(?=\s+\*?(?:\./)?boot/grub/grub\.cfg\s*$)',$md5)
        if($novo -cne $anterior){[IO.File]::WriteAllText($manifesto,$novo,(New-Object Text.UTF8Encoding($false)))}
    }
    Write-Host 'Pendrive preparado. No menu UEFI do pendrive, escolha Instalar Codut Jogos - particoes manuais.'
}
function Entrar {
    $bcd = Join-Path $env:SystemRoot 'System32\bcdedit.exe'
    $linhas = & $bcd /enum firmware /v
    if ($LASTEXITCODE) { throw 'Nao consegui ler as entradas UEFI.' }
    $id = Entrada-Debian ($linhas -join "`n")
    if ((Read-Host 'Salve seus arquivos. Digite JOGAR para reiniciar no Debian de jogos') -cne 'JOGAR') { return }
    & $bcd /set '{fwbootmgr}' bootsequence $id
    if ($LASTEXITCODE) { throw 'O firmware recusou a proxima inicializacao. O PC continua no Windows.' }
    & "$env:SystemRoot\System32\shutdown.exe" /r /t 0
    if ($LASTEXITCODE) { throw 'O reinicio nao foi concluido. A selecao vale para o proximo boot.' }
}
try {
    $identidade = [Security.Principal.WindowsIdentity]::GetCurrent()
    $admin = (New-Object Security.Principal.WindowsPrincipal($identidade)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    if (!$admin) {
        $argsAdmin='-NoProfile -ExecutionPolicy Bypass -File "{0}" -Acao {1}' -f $PSCommandPath,$Acao
        $filho=Start-Process -FilePath "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" -ArgumentList $argsAdmin -Verb RunAs -Wait -PassThru
        exit $filho.ExitCode
    }
    switch ($Acao) { Verificar { Conferir } PrepararUSB { Preparar-USB } Entrar { Entrar } }
    $resultado=0
} catch { Write-Host $_.Exception.Message -ForegroundColor Red; $resultado=1 }
Read-Host 'Pressione Enter para fechar' | Out-Null
exit $resultado
