#!/usr/bin/env bash
# Instala study.luisbretones.dev en el mismo LXC que el planificador.
# Uso, como root dentro del LXC:  bash install.sh
# Se puede repetir sin problema: solo hace lo que falte.
set -euo pipefail

APP=/opt/study
HOME_DIR=/var/lib/study
KEY="$HOME_DIR/.ssh/id_ed25519"
REPO=git@github.com:LuisBretonesVillegas/study.git

[ "$(id -u)" = 0 ] || { echo "Ejecútalo como root."; exit 1; }
cd /

echo "==> Paquetes"
apt-get update -qq
apt-get install -y -qq git python3 curl openssh-client >/dev/null

echo "==> Usuario study"
id study &>/dev/null || useradd --system --user-group --home-dir "$HOME_DIR" --shell /usr/sbin/nologin study
install -d -o study -g study -m 750 "$HOME_DIR"
install -d -o study -g study -m 700 "$HOME_DIR/.ssh"
install -d -o study -g study -m 755 "$APP"
as_study() { runuser -u study -- env HOME="$HOME_DIR" "$@"; }

# Clave pública de GitHub, la que publica en docs.github.com (así no se acepta a ciegas)
echo "github.com ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl" > "$HOME_DIR/.ssh/known_hosts"
chown study:study "$HOME_DIR/.ssh/known_hosts"

if [ ! -f "$KEY" ]; then
  as_study ssh-keygen -q -t ed25519 -N "" -C "lxc-study (solo lectura)" -f "$KEY"
fi
if ! as_study git ls-remote -q "$REPO" HEAD &>/dev/null; then
  echo
  echo "Añade esta clave en GitHub: repo study > Settings > Deploy keys > Add deploy key"
  echo "(NO marques 'Allow write access'):"
  echo
  cat "$KEY.pub"
  echo
  until as_study git ls-remote -q "$REPO" HEAD &>/dev/null; do
    read -rp "Pulsa Enter cuando la hayas añadido... "
  done
fi

echo "==> Descargando la web en $APP"
if [ -d "$APP/.git" ]; then as_study git -C "$APP" pull --ff-only -q
else as_study git clone -q "$REPO" "$APP"; fi

echo "==> Servicios"
cp "$APP"/deploy/study.service "$APP"/deploy/study-update.service "$APP"/deploy/study-update.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable -q study study-update.timer
systemctl restart study study-update.timer

echo "==> Comprobando"
sleep 2
con=$(curl -s -o /dev/null -w '%{http_code}' -H 'Cf-Access-Jwt-Assertion: prueba' http://127.0.0.1:8001/IP/ || true)
sin=$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8001/IP/ || true)
if [ "$con" = 200 ] && [ "$sin" = 403 ]; then
  echo "OK: la web funciona en http://127.0.0.1:8001 y rechaza lo que no pase por Cloudflare Access."
  echo "Sigue con los pasos de Cloudflare: están en deploy/README.md"
else
  echo "Algo falla (con cabecera: $con, sin cabecera: $sin). Mira: journalctl -u study -n 40 --no-pager"
  exit 1
fi
