# 仅在临时 Windows 构建机上下载便携版。正式工程的生成路径与本地一致。
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
try {
    $cache = New-Item -ItemType Directory -Force -Path 'tmp/ci'
    $file = 'blender-5.2.5-windows-x64.zip'
    $expected = '1fad54a676c3bb08fdcb5a2ae1eaaf02f8c492af02bd5ca292bcdbb28b6bb29a'
    $zip = Join-Path $cache.FullName $file
    $verified = $false
    foreach ($mirror in @('https://mirror.blender.org/release','https://download.blender.org/release','https://mirrors.ocf.berkeley.edu/blender/release')) {
        try {
            Invoke-WebRequest -Uri "$mirror/Blender5.2/$file" -OutFile $zip -TimeoutSec 240
            if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -eq $expected) {
                $verified = $true
                break
            }
            Write-Warning '校验值不匹配，尝试下一来源'
        } catch {
            Write-Warning $_.Exception.Message
        }
    }
    if (-not $verified) { throw '无法取得经 SHA-256 核验的 Blender 安装包' }
    [IO.Compression.ZipFile]::ExtractToDirectory($zip, $cache.FullName)
    $exe = Join-Path $cache.FullName 'blender-5.2.5-windows-x64/blender.exe'
    & ./tools/build.ps1 -Blender $exe
    if ($LASTEXITCODE) { throw '生成失败' }
    git status --short
} finally {
    Pop-Location
}
