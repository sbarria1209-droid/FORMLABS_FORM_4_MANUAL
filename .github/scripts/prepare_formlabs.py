from pathlib import Path
import hashlib
import io
import shutil
import urllib.request
import zipfile

ROOT = Path.cwd()
ARCHIVE = "FORMLABS_FORM_4_WEB_PUBLICADO.zip"
SHA256 = "e5ccff4b615a0baf7d0255ec0005b07cf38da5fa6d7a83c9bb74df8bb29556bf"
URL = "https://github.com/sbarria1209-droid/FORMLABS_FORM_4_MANUAL/releases/download/v1.0/" + ARCHIVE
FOLDERS = ["assets", "data", "documentos", "01_Documentos"]
FILES = ["Manual-Formlabs-Form-4.html", "index.html", ".nojekyll"]
if not (ROOT / FILES[0]).exists():
    with urllib.request.urlopen(URL, timeout=180) as response:
        payload = response.read()
    if hashlib.sha256(payload).hexdigest() != SHA256:
        raise RuntimeError("El paquete no coincide con la versión revisada")
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        for item in archive.infolist():
            target = (ROOT / item.filename).resolve()
            if not target.is_relative_to(ROOT.resolve()):
                raise RuntimeError("Ruta de ZIP no permitida")
            parts = Path(item.filename).parts
            if not parts or (parts[0] not in FOLDERS and item.filename not in FILES):
                raise RuntimeError("Archivo inesperado: " + item.filename)
        archive.extractall(ROOT)
(ROOT / "README.md").write_text("""# Manual Formlabs Form 4

**[ABRIR MANUAL COMPLETO EN LÍNEA](https://sbarria1209-droid.github.io/FORMLABS_FORM_4_MANUAL/Manual-Formlabs-Form-4.html)**

Página web pública, sin inicio de sesión ni descarga del ZIP.

**[Abrir la guía resumida en PDF](https://sbarria1209-droid.github.io/FORMLABS_FORM_4_MANUAL/documentos/Manual_Formlabs_Form_4_Guia_Resumida.pdf)**

Publicación inicial: 7 de diciembre de 2026.
- Logo de Formlabs corregido en la portada del HTML.
- Guía resumida de 63 páginas con enlace al manual en cada página y QR en portada y última página.
- Se conservan los contenidos, referencias y advertencias del manual original.

Las carpetas `assets/`, `data/` y `documentos/` incluyen los recursos del sitio y el PDF actualizado.
El paquete revisado está guardado en [Releases](https://github.com/sbarria1209-droid/FORMLABS_FORM_4_MANUAL/releases/tag/v1.0).
""", encoding="utf-8")
site = ROOT / "_site"
site.mkdir(exist_ok=True)
for name in FOLDERS + FILES:
    source = ROOT / name
    if source.is_dir():
        shutil.copytree(source, site / name, dirs_exist_ok=True)
    else:
        shutil.copy2(source, site / name)
print("Manual Formlabs preparado para publicación.")
