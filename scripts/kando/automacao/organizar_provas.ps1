<#
.SYNOPSIS
    Organiza PDFs de chamados (OTRS e CitSmart) da pasta Downloads para a pasta Provas/Ano/Mês.
.DESCRIPTION
    Procura na pasta de origem (STI_DOWNLOADS_DIR no .env) arquivos PDF nos padrões:
      - Chamado <numero>.pdf
      - Solicitação_ <numero> - <timestamp>.pdf
    Verifica a data de modificação (LastWriteTime), cria as pastas <Ano>/<MM - NomeDoMes>
    no destino (STI_PROVAS_DIR no .env) se não existirem e move os arquivos.
#>
[CmdletBinding()]
param(
    [string]$Origem = "",
    [string]$Destino = "",
    [switch]$Simular,
    [switch]$Silencioso
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Read-DotEnv {
    param([string]$EnvPath)
    $vars = @{}
    if (-not (Test-Path -LiteralPath $EnvPath)) {
        return $vars
    }
    foreach ($line in Get-Content -LiteralPath $EnvPath -Encoding UTF8) {
        $trimmed = $line.Trim()
        if ([string]::IsNullOrWhiteSpace($trimmed) -or $trimmed.StartsWith("#")) {
            continue
        }
        $idx = $trimmed.IndexOf("=")
        if ($idx -lt 1) {
            continue
        }
        $key = $trimmed.Substring(0, $idx).Trim()
        $val = $trimmed.Substring($idx + 1).Trim()
        if (($val.StartsWith('"') -and $val.EndsWith('"')) -or ($val.StartsWith("'") -and $val.EndsWith("'"))) {
            $val = $val.Substring(1, $val.Length - 2)
        }
        $val = $val -replace '\\\\', '\'
        $vars[$key] = $val
    }
    return $vars
}

function Show-Notification {
    param(
        [string]$Titulo,
        [string]$Mensagem,
        [string]$Tipo = "Information"
    )
    if ($Silencioso -or $IsLinux) {
        return
    }
    try {
        Add-Type -AssemblyName System.Windows.Forms
        $icon = [System.Windows.Forms.MessageBoxIcon]::$Tipo
        [System.Windows.Forms.MessageBox]::Show(
            $Mensagem,
            $Titulo,
            [System.Windows.Forms.MessageBoxButtons]::OK,
            $icon
        ) | Out-Null
    } catch {
        Write-Warning "Não foi possível exibir notificação gráfica: $_"
    }
}

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "../../..")).Path
$envVars = Read-DotEnv -EnvPath (Join-Path $repoRoot ".env")

if ([string]::IsNullOrWhiteSpace($Origem)) {
    if ($envVars.ContainsKey("STI_DOWNLOADS_DIR") -and -not [string]::IsNullOrWhiteSpace($envVars["STI_DOWNLOADS_DIR"])) {
        $Origem = $envVars["STI_DOWNLOADS_DIR"]
    } else {
        $Origem = Join-Path $env:USERPROFILE "Downloads"
    }
}

if ([string]::IsNullOrWhiteSpace($Destino)) {
    if ($envVars.ContainsKey("STI_PROVAS_DIR") -and -not [string]::IsNullOrWhiteSpace($envVars["STI_PROVAS_DIR"])) {
        $Destino = $envVars["STI_PROVAS_DIR"]
    } else {
        $msg = "Pasta de destino (STI_PROVAS_DIR) não configurada no arquivo .env."
        Write-Error $msg
        Show-Notification -Titulo "Organizar Provas" -Mensagem $msg -Tipo "Error"
        exit 1
    }
}

if (-not (Test-Path -LiteralPath $Origem)) {
    $msg = "Pasta de origem não encontrada: $Origem"
    Write-Error $msg
    Show-Notification -Titulo "Organizar Provas" -Mensagem $msg -Tipo "Error"
    exit 1
}

$mesesPtBr = @{
    1  = "01 - Janeiro"
    2  = "02 - Fevereiro"
    3  = "03 - Março"
    4  = "04 - Abril"
    5  = "05 - Maio"
    6  = "06 - Junho"
    7  = "07 - Julho"
    8  = "08 - Agosto"
    9  = "09 - Setembro"
    10 = "10 - Outubro"
    11 = "11 - Novembro"
    12 = "12 - Dezembro"
}

# Padrões de PDFs do OTRS e CitSmart
$padraoChamado = '^(Chamado\s+\d+|Solicita[çc][ãa]o_\s*\d+\s*-\s*\d+)\.pdf$'

$arquivos = @(Get-ChildItem -LiteralPath $Origem -File -Filter "*.pdf" | Where-Object {
    $_.Name -imatch $padraoChamado
})

if ($arquivos.Count -eq 0) {
    $msg = "Nenhum PDF de chamado encontrado em:`n$Origem"
    Write-Output $msg
    Show-Notification -Titulo "Organizar Provas" -Mensagem $msg -Tipo "Information"
    exit 0
}

$movidos = 0
$erros = @()
$resumoPastas = @{}

foreach ($arquivo in $arquivos) {
    $data = $arquivo.LastWriteTime
    $ano = $data.ToString("yyyy")
    $mesPasta = $mesesPtBr[$data.Month]
    $pastaDestino = Join-Path (Join-Path $Destino $ano) $mesPasta
    $caminhoFinal = Join-Path $pastaDestino $arquivo.Name
    $chavePasta = "$ano/$mesPasta"

    try {
        if ($Simular) {
            Write-Output "[SIMULAÇÃO] $($arquivo.Name) -> $chavePasta"
        } else {
            if (-not (Test-Path -LiteralPath $pastaDestino)) {
                New-Item -ItemType Directory -Path $pastaDestino -Force | Out-Null
            }
            Move-Item -LiteralPath $arquivo.FullName -Destination $caminhoFinal -Force
            Write-Output "Movido: $($arquivo.Name) -> $chavePasta"
        }
        $movidos++
        if (-not $resumoPastas.ContainsKey($chavePasta)) {
            $resumoPastas[$chavePasta] = 0
        }
        $resumoPastas[$chavePasta]++
    } catch {
        $erros += "$($arquivo.Name): $_"
    }
}

$detalhes = ($resumoPastas.GetEnumerator() | Sort-Object Name | ForEach-Object {
    "• $($_.Key): $($_.Value) arquivo(s)"
}) -join "`n"

$prefixo = if ($Simular) { "[SIMULAÇÃO] " } else { "" }
$mensagemFinal = "${prefixo}$movidos PDF(s) organizado(s) com sucesso!`n`n$detalhes"

if ($erros.Count -gt 0) {
    $mensagemFinal += "`n`nErros ($($erros.Count)):`n" + ($erros -join "`n")
    Write-Warning $mensagemFinal
    Show-Notification -Titulo "Organizar Provas (com avisos)" -Mensagem $mensagemFinal -Tipo "Warning"
    exit 1
}

Write-Output $mensagemFinal
Show-Notification -Titulo "Organizar Provas" -Mensagem $mensagemFinal -Tipo "Information"
exit 0
