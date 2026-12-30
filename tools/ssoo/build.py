"""Genera la versión estática del visor de SSOO para study.luisbretones.dev.

Mete todas las notas dentro de un solo index.html y copia las imágenes que usan.

Uso:  python tools/ssoo/build.py SSOO/apuntes/index.html
"""
import json
import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import server

MARK = "<script>\n/* ================= Modelo"


def clean(text):
    """Ajustes para la web: sin enlaces a chats y sin punto medio ni raya larga."""
    text = re.sub(r"\[([^\]]+)\]\(https://claude\.ai/chat/[^)]*\)", r"\1", text)
    text = text.replace(" \u00b7 ", " | ").replace("\u00b7", "|")
    text = text.replace(" \u2014 ", ": ").replace("\u2014", "-")
    return text


def main():
    if len(sys.argv) != 2:
        sys.exit("Uso: build.py <ruta de salida/index.html>")
    out = Path(sys.argv[1]).resolve()
    html = (Path(__file__).parent / "viewer.html").read_text(encoding="utf-8")
    if MARK not in html:
        sys.exit("No encuentro el punto de inserción en viewer.html")

    files = server.tree(full=True)
    for f in files:
        f["text"] = clean(f["text"])
    data = {"built": int(time.time() * 1000), "files": files}
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = html.replace("<title>Apuntes SSOO</title>",
                        "<title>Apuntes SSOO | Luis Bretones</title>\n<meta name=\"robots\" content=\"noindex\">\n<link rel=\"icon\" type=\"image/svg+xml\" href=\"/favicon.svg\">")
    html = html.replace(MARK, f"<script>window.EMBEDDED = {payload};</script>\n{MARK}", 1)

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8", newline="\n")

    # imágenes usadas con ![[...]]
    used = set()
    for f in files:
        used.update(m.strip() for m in re.findall(r"!\[\[([^\]|]+)", f["text"]))
    img_dir = out.parent / "img"
    img_dir.mkdir(exist_ok=True)
    copied = 0
    for name in sorted(used):
        src = server.IMAGES / name
        if src.is_file():
            shutil.copy2(src, img_dir / name)
            copied += 1
        else:
            print("Falta la imagen:", name)
    print(f"{out}  ({len(files)} notas, {copied} imágenes, {out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
