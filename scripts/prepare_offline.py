"""Prepare the desktop frontend with pinned, local runtime assets."""
from pathlib import Path
from urllib.request import Request, urlopen
import hashlib
import base64
import json
import io
import re
import tarfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "frontend"
VENDOR = OUT / "vendor"
LOCKFILE = ROOT / "scripts" / "offline-assets.sha256.json"

with open(LOCKFILE, encoding="utf-8") as f:
    HASHES = json.load(f)

def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0 Chrome/131.0.0.0 Safari/537.36"}), timeout=120) as response:
        data = response.read()

    actual = hashlib.sha256(data).hexdigest()
    esperado = HASHES.get(url)
    if not esperado:
        raise ValueError(f"No hay hash registrado para: {url}")
    if actual != esperado:
        raise ValueError(f"Integridad incorrecta: {url}")
    return data

def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)

def asset(url, name):
    save(VENDOR / name, fetch(url))

html = (ROOT / "NovaCodeIDE.html").read_text(encoding="utf-8")
assets = {
    "https://cdn.tailwindcss.com": ("https://cdn.tailwindcss.com/3.4.17", "tailwind.js"),
    "https://unpkg.com/lucide@latest": ("https://unpkg.com/lucide@0.468.0/dist/umd/lucide.min.js", "lucide.js"),
    "https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js": ("https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js", "jszip.js"),
}
for old, (url, name) in assets.items():
    asset(url, name)
    html = html.replace(old, "./vendor/" + name)

monaco = "https://cdnjs.cloudflare.com/ajax/libs/monaco-editor/0.45.0/min/vs"
with tarfile.open(fileobj=io.BytesIO(fetch("https://registry.npmjs.org/monaco-editor/-/monaco-editor-0.45.0.tgz")), mode="r:gz") as archive:
    for member in archive.getmembers():
        if member.isfile() and member.name.startswith("package/min/vs/"):
            relative = Path(member.name.removeprefix("package/min/vs/"))
            if ".." in relative.parts or relative.is_absolute():
                raise ValueError("Invalid archive path")
            save(VENDOR / "monaco/vs" / relative, archive.extractfile(member).read())
        elif member.isfile() and member.name in ("package/LICENSE", "package/ThirdPartyNotices.txt"):
            save(VENDOR / "monaco" / Path(member.name).name, archive.extractfile(member).read())
html = html.replace(monaco, "./vendor/monaco/vs")

font_url = "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap"
css = fetch(font_url).decode("utf-8")
for i, url in enumerate(dict.fromkeys(re.findall(r"url\(['\"]?(https://[^)'\"\s]+)", css))):
    name = "font-" + str(i) + "." + url.rsplit(".", 1)[-1]
    asset(url, "fonts/" + name)
    css = css.replace(url, "./" + name)
save(VENDOR / "fonts/fonts.css", css.encode("utf-8"))
html = html.replace(font_url, "./vendor/fonts/fonts.css")
html = re.sub(r'\s*<link rel="preconnect" href="https://fonts\.(?:googleapis|gstatic)\.com"[^>]*>', "", html)

pyodide = "https://cdn.jsdelivr.net/pyodide/v0.25.0/full/"
for name in ("pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"):
    asset(pyodide + name, "pyodide/" + name)
html = html.replace(pyodide, "./vendor/pyodide/")
html = html.replace("await loadPyodide()", "await loadPyodide({ indexURL: new URL('./vendor/pyodide/', document.baseURI).href })")
DEPENDENCIAS_EXTERNAS = [
    "https://cdn.tailwindcss.com",
    "https://unpkg.com/lucide",
    "https://cdnjs.cloudflare.com/ajax/libs/jszip",
    "https://cdnjs.cloudflare.com/ajax/libs/monaco-editor",
    "https://fonts.googleapis.com",
    "https://fonts.gstatic.com",
    "https://cdn.jsdelivr.net/pyodide",
]
for url in DEPENDENCIAS_EXTERNAS:
    if url in html:
        raise RuntimeError(f"Dependencia externa sin reemplazar: {url}")

save(OUT / "NovaCodeIDE.html", html.encode("utf-8"))
# Authorize only the trusted bootstrap by its exact hash, even in an opaque origin.
runner = (ROOT / "scripts" / "js-runner.js").read_text(encoding="utf-8")
if "</script" in runner.lower():
    raise ValueError("Invalid runner bootstrap")
digest = base64.b64encode(hashlib.sha256(runner.encode("utf-8")).digest()).decode("ascii")
runner_html = (ROOT / "scripts" / "js-runner.html").read_text(encoding="utf-8")
runner_html = runner_html.replace("script-src 'self'", "script-src 'sha256-" + digest + "'")
runner_html = runner_html.replace('<script src="./js-runner.js"></script>', "<script>" + runner + "</script>")
save(OUT / "js-runner.html", runner_html.encode("utf-8"))
save(OUT / "python-runner.js", (ROOT / "scripts" / "python-runner.js").read_bytes())
print("Offline frontend prepared.")
