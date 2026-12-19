# 使用 Blender 后台构建。首次从 Git 恢复贴图时使用系统 Python 或项目虚拟环境。
param(
    [string]$Blender = $env:BLENDER,
    [ValidateSet('all','build','check','render','audit')][string]$Task = 'all',
    [string[]]$Shots = @(0,9,17,26,31,38,48,53,58,64,69,75,78,79,80,82,"D1","D2","D3","D4","D5"),
    [string]$Python,
    [switch]$Rebake
)
$ErrorActionPreference = 'Stop'
if (-not $Blender) {
    # 受限进程可能重定向 LOCALAPPDATA，同时检查实际的用户安装目录。
    $paths = @(
        "$env:LOCALAPPDATA\Programs\Blender Foundation\Blender 5.2\blender.exe",
        "$env:USERPROFILE\AppData\Local\Programs\Blender Foundation\Blender 5.2\blender.exe",
        "$env:ProgramFiles\Blender Foundation\Blender 5.2\blender.exe"
    )
    $Blender = $paths | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
    if (-not $Blender) {
        $candidate = Get-Command blender -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($candidate) { $Blender = $candidate.Source }
    }
}
if (-not $Blender) { throw '请设置 BLENDER 环境变量，或给出 -Blender 参数。' }
$Blender = (Resolve-Path -LiteralPath $Blender).Path
if ($Python) { $Python = (Resolve-Path -LiteralPath $Python).Path }
Push-Location $PSScriptRoot
$old = @{}
try {
    foreach ($p in 'logs','tmp','images') { New-Item -ItemType Directory -Force -Path $p | Out-Null }
    $work = (Resolve-Path -LiteralPath tmp).Path
    foreach ($key in 'TMP','TEMP','TMPDIR','CUDA_CACHE_PATH','OPTIX_CACHE_PATH','BLENDER_USER_RESOURCES','HOME','USERPROFILE','LOCALAPPDATA','PYTHONDONTWRITEBYTECODE','PYTHONUTF8') {
        $old[$key] = [Environment]::GetEnvironmentVariable($key,'Process')
        $value = if ($key.StartsWith('PYTHON')) { '1' } else { $work }
        [Environment]::SetEnvironmentVariable($key,$value,'Process')
    }
    $cmd = @('-b','--factory-startup','--disable-autoexec')
    $scene = './潮南热电厂.blend'
    if ($Task -in 'all','build') {
        if ($Rebake -or -not (Test-Path -LiteralPath 'surface/onsite.npz' -PathType Leaf)) {
            if (-not $Python) {
                $Python = @('.venv/Scripts/python.exe','.venv/bin/python') | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
                if (-not $Python) {
                    $py = Get-Command python -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
                    if ($py) { $Python = $py.Source }
                }
            }
            if (-not $Python) { throw '请按 README 创建 Python 3.13 虚拟环境并安装 requirements.txt。' }
            Write-Host '从两张随附的采样图生成表面纹理和道路磨损数据'
            & $Python -B src/recover.py
            if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath 'surface/onsite.npz')) {
                throw '贴图生成失败，请核对两张原片采样图和 requirements.txt 中的依赖。'
            }
        }
        if (Test-Path -LiteralPath $scene) {
            $name = 'tmp/原工程_' + (Get-Date -Format yyyyMMdd_HHmmss_fff) + '.blend'
            Copy-Item -LiteralPath $scene -Destination $name
            Write-Host "已备份至 $name"
        }
        & $Blender @cmd --python-exit-code 5 -P src/build.py
        if ($LASTEXITCODE) { throw '构建失败' }
    }
    if ($Task -in 'all','check','build') {
        & $Blender @cmd $scene --python-exit-code 5 -P src/verify.py
        if ($LASTEXITCODE) { throw '工程自检失败' }
    }
    if ($Task -eq 'audit') {
        $audit = @(0..82) + @('D1','D2','D3','D4','D5')
        & $Blender @cmd $scene --python-exit-code 5 -P src/render.py '--' 'audit' @audit
        if ($LASTEXITCODE) { throw '航线预览失败' }
    }
    if ($Task -in 'all','render') {
        & $Blender @cmd $scene --python-exit-code 5 -P src/render.py '--' @Shots
        if ($LASTEXITCODE) { throw '渲染失败' }
    }
}
finally {
    foreach ($key in $old.Keys) { [Environment]::SetEnvironmentVariable($key,$old[$key],'Process') }
    Pop-Location
}
