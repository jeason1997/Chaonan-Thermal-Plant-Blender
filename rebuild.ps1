# 使用 Blender 后台构建。使用 -Setup 在本项目内准备贴图生成环境。
param(
    [string]$Blender = $env:BLENDER,
    [ValidateSet('all','build','check','render','audit','weather','full')][string]$Task = 'all',
    [string[]]$Shots = @(0,9,17,26,31,38,48,53,58,64,69,75,78,79,80,82,"D1","D2","D3","D4","D5"),
    [ValidatePattern('^(?:[0-7]?[0-9]|8[0-2]|[Dd][1-5])$')][string]$View = '38',
    [string[]]$Presets = @(),
    [string]$Python,
    [switch]$Setup,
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
$localPython = Join-Path (Split-Path -Parent $Blender) '5.2/python/bin/python.exe'
if ($Task -eq 'full') { $Setup = $true; $Rebake = $true }
if ($Setup -and -not $Python) {
    # 官方 Windows 版 Blender 自带 Python 3.13。只用它创建环境，不改动安装目录。
    if (Test-Path -LiteralPath $localPython -PathType Leaf) { $Python = $localPython }
    else {
        $py = Get-Command python -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if (-not $py) { throw '未找到 Blender 自带的 Python，请用 -Python 指定 64 位 Python 3.13。' }
        $Python = $py.Source
    }
}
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
    $venv = Join-Path $work 'scene-venv'
    $venvPython = Join-Path $venv 'Scripts/python.exe'
    if ($Setup) {
        Write-Host '准备项目专用的 Python 环境，首次运行需要联网下载依赖。'
        if (-not (Test-Path -LiteralPath $venvPython -PathType Leaf)) {
            & $Python -I -B -m venv $venv
            if ($LASTEXITCODE -or -not (Test-Path -LiteralPath $venvPython)) {
                throw '无法创建虚拟环境，请检查 Python 版本和项目目录的写权限。'
            }
        }
        $Python = $venvPython
        & $Python -I -B -m pip --isolated install --disable-pip-version-check --no-cache-dir --no-input '--only-binary=:all:' -r requirements.txt
        if ($LASTEXITCODE) { throw '依赖安装失败，请检查网络或按 README 使用已安装依赖的 Python。' }
    }
    if ($Task -in 'all','build','full') {
        if ($Rebake -or -not (Test-Path -LiteralPath 'surface/onsite.npz' -PathType Leaf)) {
            if (-not $Python) {
                $Python = @('.venv/Scripts/python.exe','.venv/bin/python',$venvPython) | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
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
    if ($Task -in 'all','check','build','full') {
        & $Blender @cmd $scene --python-exit-code 5 -P src/verify.py
        if ($LASTEXITCODE) { throw '工程自检失败' }
    }
    if ($Task -in 'weather','render','audit' -and -not (Test-Path -LiteralPath $scene)) {
        throw '未找到工程。请先双击一键生成.cmd，或执行 .\rebuild.ps1 -Task build -Setup。'
    }
    if ($Task -eq 'weather') {
        & $Blender @cmd $scene --python-exit-code 5 -P src/render.py '--' 'climate' $View @Presets
        if ($LASTEXITCODE) { throw '天气渲染失败' }
    }
    if ($Task -eq 'audit') {
        $audit = @(0..82) + @('D1','D2','D3','D4','D5')
        & $Blender @cmd $scene --python-exit-code 5 -P src/render.py '--' 'audit' @audit
        if ($LASTEXITCODE) { throw '航线预览失败' }
    }
    if ($Task -in 'all','render','full') {
        & $Blender @cmd $scene --python-exit-code 5 -P src/render.py '--' @Shots
        if ($LASTEXITCODE) { throw '渲染失败' }
    }
    if ($Task -eq 'full') {
        # 两个全套天气机位和两处建筑细节。旧版本和整段原片不参与输出。
        foreach ($camera in '38','58','D3','69') {
            $states = @()
            if ($camera -in 'D3','69') { $states = @('night','rainnight','day') }
            & $Blender @cmd $scene --python-exit-code 5 -P src/render.py '--' 'climate' $camera @states
            if ($LASTEXITCODE) { throw "环境图渲染失败，机位 $camera" }
        }
        foreach ($script in 'src/review.py','src/weather_review.py','src/night_compare.py') {
            & $Python -B $script
            if ($LASTEXITCODE) { throw "生成预览失败，脚本 $script" }
        }
    }
    if ($Task -in 'build','all','full') {
        Write-Host "已完成生成和验证。工程位置 $( (Resolve-Path -LiteralPath $scene).Path )"
    }
}
finally {
    foreach ($key in $old.Keys) { [Environment]::SetEnvironmentVariable($key,$old[$key],'Process') }
    Pop-Location
}
