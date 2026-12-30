"""Servidor local del visor de SSOO.

Lee las notas de Sistemas Operativos del vault de Obsidian y las sirve en una página como la de IP.
La página consulta /api/tree cada segundo, así que al guardar en Obsidian se actualiza sola.

Uso:  python tools/ssoo/server.py [puerto]
"""
import http.server
import json
import os
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
VAULT = Path(os.environ.get("SSOO_VAULT", r"C:\Users\lbv\Syncthing\UNIVERSIDAD-OBSIDIAN\UNIVERSIDAD-OBSIDIAN"))
ROOT = VAULT / "UNIVERSIDAD-SEGUNDO" / "PRIMER-CUATRIMESTRE" / "SSOO"
IMAGES = VAULT.parent / "-IMAGENES" / "IMAGENES"


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


def tree(full=False):
    files = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        for name in sorted(filenames):
            p = Path(dirpath) / name
            if p.suffix.lower() != ".md":
                continue
            st = p.stat()
            item = {"path": nfc(p.relative_to(ROOT).as_posix()), "mtime": st.st_mtime_ns, "size": st.st_size}
            if full:
                item["text"] = p.read_text(encoding="utf-8", errors="replace")
            files.append(item)
    return files


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT), **kw)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_bytes(self, body: bytes, ctype: str):
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            self.send_bytes((HERE / "viewer.html").read_bytes(), "text/html; charset=utf-8")
            return
        if path.startswith("/api/tree"):
            body = json.dumps(tree(full="full=1" in self.path), ensure_ascii=False).encode("utf-8")
            self.send_bytes(body, "application/json; charset=utf-8")
            return
        if path.startswith("/img/"):
            from urllib.parse import unquote
            name = Path(unquote(path[5:])).name
            f = IMAGES / name
            if f.is_file():
                ctype = "image/png" if f.suffix.lower() == ".png" else "image/jpeg"
                self.send_bytes(f.read_bytes(), ctype)
            else:
                self.send_error(404)
            return
        super().do_GET()

    def guess_type(self, path):
        if str(path).endswith(".md"):
            return "text/plain; charset=utf-8"
        return super().guess_type(path)

    def log_message(self, fmt, *args):
        if "/api/tree" not in (args[0] if args else ""):
            super().log_message(fmt, *args)


if __name__ == "__main__":
    PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8768
    with http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler) as httpd:
        print(f"Visor de SSOO en http://localhost:{PORT}/  (notas: {ROOT})", flush=True)
        httpd.serve_forever()
