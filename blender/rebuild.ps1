# 使用 Blender 后台构建。使用 -Setup 在本项目内准备贴图生成环境。
param(
    [string]$Blender = $env:BLENDER,
    [ValidateSet('scene','animation','motion','all','build','check','render','audit','weather','walk','windows','facade','full')][string]$Task = 'scene',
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
$scene = './潮南热电厂.blend'
# 旧任务名仍可用，所有构建入口仅产生一个主工程。
if ($Task -in 'motion','animation') { $Task = 'build' }
$stage = './.潮南热电厂.writing.blend'
if ($Setup -and -not $Python) {
    # 发行版可能精简了 venv 或 ensurepip。仅用可创建虚拟环境的解释器，不改动 Blender 安装。
    if (Test-Path -LiteralPath $localPython -PathType Leaf) {
        & $localPython -I -B -c "import importlib.util as u, sys; sys.exit(0 if all(u.find_spec(m) for m in ('venv','ensurepip','ssl')) else 1)"
        if ($LASTEXITCODE -eq 0) { $Python = $localPython }
    }
    if (-not $Python) {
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
    $venv = Join-Path $work 'scene-venv'
    $venvPython = Join-Path $venv 'Scripts/python.exe'
    if ($Task -in 'scene','build','all','full') {
        foreach ($inputPath in '../reference/samples/CN_78.jpg','../reference/samples/CN_82.jpg','src/flight.json','materials/credits.json') {
            if (-not (Test-Path -LiteralPath $inputPath -PathType Leaf)) {
                throw "缺少重建输入 $inputPath。请保留完整仓库目录结构，包含 reference/samples、blender/src 和 blender/materials。"
            }
        }
    }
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
    if ($Task -in 'scene','all','build','full') {
        if ($Task -eq 'scene' -or $Rebake -or -not (Test-Path -LiteralPath 'surface/onsite.npz' -PathType Leaf)) {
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
        $previous = if (Test-Path -LiteralPath $scene) { (Get-FileHash -LiteralPath $scene).Hash }
        & $Blender @cmd --python-exit-code 5 -P src/build.py
        if ($LASTEXITCODE -or -not (Test-Path -LiteralPath $stage -PathType Leaf)) { throw '生成失败，原工程保持不变。' }
    }
    if ($Task -in 'scene','all','check','build','full') {
        $check = if ($Task -eq 'check') { $scene } else { $stage }
        if (-not (Test-Path -LiteralPath $check -PathType Leaf)) { throw '请先构建主工程。' }
        & $Blender @cmd $check --python-exit-code 5 -P src/verify.py
        if ($LASTEXITCODE) { throw '机位、天气或动态验证失败，原工程保持不变。' }
        & $Blender @cmd $check --python-exit-code 5 -P src/flight_render.py '--' '--verify'
        if ($LASTEXITCODE) { throw '4K 漫游验证失败，原工程保持不变。' }
        if ($Task -ne 'check') {
            $target = Join-Path $PSScriptRoot '潮南热电厂.blend'
            if (Test-Path -LiteralPath $target) {
                if ($previous -ne (Get-FileHash -LiteralPath $target).Hash) { throw '生成期间主工程已被编辑，已保留两个版本。' }
                $backup = Join-Path $work ('原工程_' + (Get-Date -Format yyyyMMdd_HHmmss_fff) + '.blend')
                [System.IO.File]::Replace((Resolve-Path -LiteralPath $stage).Path,$target,$backup)
                Write-Host "已保留上次工程 $backup"
            } else {
                Move-Item -LiteralPath $stage -Destination $target
            }
        }
        Write-Host "统一工程验证通过 $( (Resolve-Path -LiteralPath $scene).Path )"
    }
    if ($Task -in 'weather','render','audit','walk','windows','facade' -and -not (Test-Path -LiteralPath $scene)) {
        throw '未找到工程。请先双击一键生成.cmd，或执行 .\rebuild.ps1 -Task build -Setup。'
    }
    if ($Task -eq 'facade') {
        & $Blender @cmd $scene --python-exit-code 5 -P src/facade_review.py '--' 8 window 8_night 10 7 9 seal turbine porch straight_cloud reverse
        if ($LASTEXITCODE) { throw '建筑近景渲染失败' }
    }
    if ($Task -eq 'windows') {
        & $Blender @cmd --python-exit-code 5 -P src/audit_windows.py
        if ($LASTEXITCODE) { throw '窗后遮挡检查未完成' }
        Write-Host '请查看 tmp/window-audit 中的疑似封堵报告。'
    }
    if ($Task -eq 'walk') {
        & $Blender @cmd $scene --python-exit-code 5 -P src/walk.py '--' 0 1 2 3 4 5 6 7 8 9 10
        if ($LASTEXITCODE) { throw '步行机位渲染失败' }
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
    if ($Task -in 'scene','build','all','full') {
        Write-Host "已完成生成和验证。工程位置 $( (Resolve-Path -LiteralPath $scene).Path )"
    }
}
finally {
    foreach ($key in $old.Keys) { [Environment]::SetEnvironmentVariable($key,$old[$key],'Process') }
    Pop-Location
}
