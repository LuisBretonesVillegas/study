# Study con acceso protegido, como el planificador

> **Pendiente.** De momento study sigue público en GitHub Pages. Esta es la guía para la migración.

Cuando se migre, la web correrá en el LXC del planificador (`127.0.0.1:8001`). El túnel de Cloudflare la publicará y
**Cloudflare Access** pedirá un código por correo antes de dejar pasar. Se actualizará sola desde GitHub cada 10 minutos.

El orden importa: Access se crea **antes** de publicar el túnel.

## 1. En el LXC (como root)
Con el repo todavía público, descarga el instalador y ejecútalo:
```bash
curl -fsSLo /root/study-install.sh https://raw.githubusercontent.com/LuisBretonesVillegas/study/main/deploy/install.sh
```
```bash
bash /root/study-install.sh
```
Te enseña una clave pública: añádela en GitHub, repo `study` > Settings > Deploy keys, **sin** permiso de escritura.

## 2. Cloudflare Access
Zero Trust > Access > Applications > Add an application > Self-hosted:
- Dominio: `study.luisbretones.dev`, sin ruta.
- Política: la misma que el planificador (Allow, solo tu correo).

## 3. Apagar GitHub Pages
Repo `study` > Settings > Pages > Unpublish site, y quita el dominio personalizado.
Hazlo aunque el repo vaya a ser privado: con GitHub Pro, Pages sigue siendo público.

## 4. Pasar el dominio al túnel
1. Cloudflare > `luisbretones.dev` > DNS: borra el registro `study` que apunta a GitHub.
2. Zero Trust > Networks > Tunnels > el del planificador > Public Hostname > Add:
   `study` . `luisbretones.dev`, tipo HTTP, URL `localhost:8001`.

Comprueba en una ventana de incógnito que `https://study.luisbretones.dev` pide el código, también en `/IP/`.

## 5. Repos privados
En `study` y en `JAVA-MASTERCLASS`: Settings > General > Danger Zone > Change visibility > Private.

## 6. Clave para la actualización nocturna de IP
Con `JAVA-MASTERCLASS` privado, el workflow necesita leerlo. En Git Bash:
```bash
ssh-keygen -t ed25519 -N "" -C "study lee JAVA-MASTERCLASS" -f ~/jm_key
```
- `~/jm_key.pub` va a `JAVA-MASTERCLASS` > Settings > Deploy keys (sin escritura).
- `~/jm_key` va a `study` > Settings > Secrets and variables > Actions > New repository secret, con el nombre `JAVA_MASTERCLASS_KEY`.

Después borra las dos copias: `rm ~/jm_key ~/jm_key.pub`. Para probarlo: `study` > Actions > Update IP notes > Run workflow.

## Mantenimiento
- Actualizar ya: `systemctl start study-update`
- Si cambia algo de `deploy/`: `bash /opt/study/deploy/install.sh`
- Logs: `journalctl -u study -u study-update -n 50`

Si `serve.py` responde 403, la petición no ha pasado por Access. Es a propósito.
