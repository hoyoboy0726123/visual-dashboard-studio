# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec：把後端 + 已建置的前端打包成單一 exe
from PyInstaller.utils.hooks import collect_all, collect_submodules

datas = []
binaries = []
hiddenimports = []

# 需完整收集的套件（含資料檔/動態匯入/原生 DLL）
_PKGS = [
    'markitdown', 'google.genai', 'google.ai', 'pydantic', 'pydantic_settings',
    'uvicorn', 'fastapi', 'starlette', 'anyio', 'sqlalchemy',
    # markitdown 解析各格式所需
    'mammoth', 'pdfminer', 'openpyxl', 'pptx', 'lxml', 'bs4', 'markdownify',
    'charset_normalizer', 'magika',
]

# 排除不需要的重量級套件（多由 onnxruntime.transformers 間接帶入，實際用不到）
_EXCLUDES = [
    'torch', 'torchvision', 'torchaudio', 'transformers', 'tensorflow',
    'tensorboard', 'matplotlib', 'sympy', 'scipy', 'IPython', 'ipykernel',
    'notebook', 'jupyter', 'onnxruntime.transformers',
]
for pkg in _PKGS:
    try:
        d, b, h = collect_all(pkg)
        datas += d
        binaries += b
        hiddenimports += h
    except Exception:
        pass

hiddenimports += collect_submodules('app')
hiddenimports += ['uvicorn.logging', 'uvicorn.loops.auto', 'uvicorn.protocols.http.auto',
                  'uvicorn.protocols.websockets.auto', 'uvicorn.lifespan.on']

# 前端建置產物與範例檔（唯讀資源，放入 bundle）
datas += [('../frontend/dist', 'frontend_dist'), ('samples', 'samples')]

a = Analysis(
    ['run.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=_EXCLUDES,
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='VisualDashboardStudio',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    icon=None,
)
