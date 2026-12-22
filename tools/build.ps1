# 一次调用构建可编辑场景和浏览器漫游。该入口不会发起长视频渲染。
param(
    [string]$Blender = $env:BLENDER,
    [string]$Python,
    [switch]$UseExistingPython
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
$previous = $env:BLENDER
try {
    $argsBuild = @{Task='scene'}
    if ($Blender) {
        $env:BLENDER = (Resolve-Path -LiteralPath $Blender).Path
        $argsBuild.Blender = $env:BLENDER
    }
    if ($Python) {
        $Python = (Resolve-Path -LiteralPath $Python).Path
        $argsBuild.Python = $Python
    }
    if (-not $UseExistingPython) {
        $argsBuild.Setup = $true
        $Python = Join-Path $root 'blender/tmp/scene-venv/Scripts/python.exe'
    } elseif (-not $Python) {
        $Python = (Get-Command python -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
        $argsBuild.Python = $Python
    }
    Write-Host '1/2  生成静态场景和山海动画，回读检查'
    & ./blender/rebuild.ps1 @argsBuild
    if ($LASTEXITCODE -ne 0) { throw 'Blender 生成失败' }
    Write-Host '2/2  导出漫游、分区模型、部署目录和离线包'
    & $Python -B -X utf8 tools/web/web_sync.py --zip
    if ($LASTEXITCODE -ne 0) { throw '网页导出失败' }
    foreach ($file in @('blender/潮南热电厂.blend','blender/潮南漫游_从清晨到入夜_4K30_HDR10_山海修订版.blend',
                       'web/assets/version.js','output/site/index.html','output/site/assets/mobile.js','output/web/潮南热电厂_网页漫游.zip')) {
        if (!(Test-Path -LiteralPath $file -PathType Leaf) -or (Get-Item -LiteralPath $file).Length -le 0) {
            throw "未生成 $file"
        }
    }
    Write-Host '已生成。可双击 web/index.html 或启动网页.cmd。4K 视频需单独渲染。'
}
finally {
    $env:BLENDER = $previous
    Pop-Location
}
