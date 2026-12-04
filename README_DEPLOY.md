# Guía exacta de uso: `deploy_infra.sh`

Este script despliega automáticamente toda la arquitectura (**Nginx TLS + Varnish + Apache2 Balanceador + Nodo 1 + Nodo 2 + Telemetría + GoAccess**) sobre dos instancias EC2 de AWS a partir de la carpeta `configs/`.

---

## 1. Qué hay que poner en cada parámetro

Al ejecutar `./deploy_infra.sh`, tienes que sustituir cada valor por el de tus instancias:

| Parámetro | Qué debes poner aquí | Ejemplo real |
| :--- | :--- | :--- |
| `--dom` | Tu dominio (No-IP o propio) apuntando a la IP pública del Nodo 1 | `srpotato.ddns.net` |
| `--email` | Tu correo electrónico para avisos de renovación de Let's Encrypt | `tu_correo@ejemplo.com` |
| `--n1-ip` | **IPv4 pública** de la Máquina 1 (Debian 13) en la consola de AWS | `98.90.200.9` |
| `--n1-priv` | **IPv4 privada** de la Máquina 1 (Debian 13) dentro de la VPC | `172.31.31.119` |
| `--n1-key` | **Ruta en tu PC** al archivo `.pem` de SSH de la Máquina 1 | `~/Escritorio/AWS.pem` |
| `--n2-ip` | **IPv4 pública** de la Máquina 2 (Amazon Linux 2023) en AWS | `54.159.50.29` |
| `--n2-priv` | **IPv4 privada** de la Máquina 2 (Amazon Linux 2023) en la VPC | `172.31.46.234` |
| `--n2-key` | **Ruta en tu PC** al archivo `.pem` de SSH de la Máquina 2 | `~/Escritorio/Claves-apache.pem` |

> **Importante sobre las claves `.pem`**: Antes de ejecutar el script, asegúrate de que ambos `.pem` tienen permisos `400`:
> ```bash
> chmod 400 ~/Escritorio/AWS.pem ~/Escritorio/Claves-apache.pem
> ```

---

## 2. Qué archivos modifica y en qué ruta los coloca el script

El script lee los archivos de la carpeta `configs/` (en el mismo directorio donde está `deploy_infra.sh`) y los instala en estas rutas:

### En el Nodo 2 (Amazon Linux 2023 · usuario `ec2-user`)
* **`/etc/httpd/conf/httpd.conf`**: fuerza `Listen 80`.
* **`/etc/httpd/conf.d/telemetry.conf`**: activa `ExtendedStatus On`, habilita `/server-status` permitiendo `127.0.0.1` y la IP privada del Nodo 1 (`--n1-priv`), y registra latencias en `logs/telemetry.log`.
* **`/var/www/html/{index.html,styles.css,app.js}`**: copia `configs/nodo2_al2023/var/www/html/index.html` junto con `styles.css` y `app.js` de `configs/nodo1_debian13/var/www/html/`.

### En el Nodo 1 (Debian 13 · usuario `admin`)
* **`/etc/nginx/sites-available/default`**: proxy inverso HTTPS (`:443`), estáticos, `/telemetria.html`, `/goaccess.html`, `/api/telemetry`, `/ws` (WebSocket) y `proxy_pass` hacia Varnish (`127.0.0.1:6081`). Certbot lo completa con el dominio de `--dom`.
* **`/etc/nginx/conf.d/telemetry.conf`**: expone `stub_status` en `127.0.0.1:8090/nginx_status`.
* **`/etc/varnish/default.vcl`**: apunta a `127.0.0.1:8080` (Apache balanceador), hace `return (pass)` en `/` y añade cabecera `X-Cache`.
* **`/etc/apache2/ports.conf`**: deja Apache escuchando en `127.0.0.1:8080` y `127.0.0.1:8081`.
* **`/etc/apache2/sites-available/balanceador.conf`**: sustituye automáticamente `172.31.46.234` por tu `--n2-priv` en `BalancerMember http://<N2_PRIV>:80`.
* **`/usr/local/bin/telemetry_api.py`** y **`/etc/systemd/system/srpotato-telemetry.service`**: sustituye `172.31.46.234` por tu `--n2-priv` y levanta la API JSON en `127.0.0.1:8091`.
* **`/etc/systemd/system/goaccess-report.service`**: sustituye `srpotato.ddns.net` por tu `--dom` en `--ws-url=wss://<DOM>:443/ws` y genera `/var/www/html/goaccess.html` en tiempo real desde `/var/log/varnish/varnishncsa.log`.
* **`/var/www/html/{index.html,styles.css,app.js,telemetria.html}`**: copia toda la web y el dashboard de telemetría.

---

## 3. Requisitos en los Security Groups de AWS antes de lanzar el script
* **Máquina 1**: abrir entrada `22` (SSH), `80` (HTTP) y `443` (HTTPS) desde `0.0.0.0/0`.
* **Máquina 2**: abrir entrada `22` (SSH) desde tu IP y `80` (HTTP) desde `--n1-priv/32` (o `0.0.0.0/0`).

---

## 4. Comando listo para ejecutar (ejemplo)

```bash
unzip srpotato_aws_documentacion_y_configs.zip -d srpotato-deploy
cd srpotato-deploy
chmod +x deploy_infra.sh

./deploy_infra.sh \
  --dom srpotato.ddns.net \
  --email tu_correo@ejemplo.com \
  --n1-ip 98.90.200.9 \
  --n1-priv 172.31.31.119 \
  --n1-key ~/Escritorio/AWS.pem \
  --n2-ip 54.159.50.29 \
  --n2-priv 172.31.46.234 \
  --n2-key ~/Escritorio/Claves-apache.pem
```
