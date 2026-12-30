"""Servidor de study.luisbretones.dev dentro del LXC (solo escucha en 127.0.0.1).

Delante va el túnel de Cloudflare con Cloudflare Access, que pide un código por correo.
Access añade la cabecera Cf-Access-Jwt-Assertion a cada petición que deja pasar: si no viene,
se responde 403. Así, si se publica el túnel sin configurar Access, la web no queda abierta
sin querer. Es una red de seguridad, no el control de acceso: el control de acceso es Access.

Uso:  python3 deploy/serve.py [puerto]
"""
import http.server
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = {"deploy", "tools", "README.md", "CNAME"}      # del repo, pero no de la web


class Handler(http.server.SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT), **kw)

    def send_head(self):
        if not self.headers.get("Cf-Access-Jwt-Assertion"):
            self.send_error(403, "Forbidden")
            return None
        try:
            parts = Path(self.translate_path(self.path)).resolve().relative_to(ROOT).parts
        except ValueError:
            parts = (".",)
        if any(p.startswith(".") for p in parts) or (parts and parts[0] in PRIVATE):
            self.send_error(404, "Not Found")
            return None
        return super().send_head()

    def list_directory(self, path):                       # nada de listados de carpetas
        self.send_error(404, "Not Found")
        return None

    def end_headers(self):
        self.send_header("Cache-Control", "private, no-cache")
        self.send_header("X-Robots-Tag", "noindex, nofollow")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "same-origin")
        super().end_headers()

    def version_string(self):
        return "study"

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8001
    http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
