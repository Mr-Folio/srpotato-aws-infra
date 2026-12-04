# SrPotato Cloud · Infraestructura Web Distribuida en AWS

Despliegue completo de alta disponibilidad sobre **2 instancias EC2 en AWS** (`Debian 13` + `Amazon Linux 2023`) con **Nginx TLS (Certbot)**, **Varnish Cache**, **Apache2 Balanceador (`mod_proxy_balancer`)**, **telemetría en vivo** y **GoAccess en tiempo real por WebSocket**.

## Arquitectura

```text
Cliente (HTTPS :443) ──▶ srpotato.ddns.net
        │
        ▼
┌─────────────────────────────────────────────────────────────────┐
│ NODO 1 · Debian 13 (Edge + Cache + Balanceador + Backend 1)     │
│  • Nginx (:80/:443) ─▶ TLS Certbot + estáticos + /ws + /api     │
│  • Varnish (:6081)  ─▶ Caché HTTP en RAM + varnishncsa log      │
│  • Apache2 (:8080)  ─▶ mod_proxy_balancer (Round-Robin)         │
│       ├──▶ Nodo 1: Apache2 local (127.0.0.1:8081)               │
│       └──▶ Nodo 2: Apache httpd (IP_PRIVADA_NODO2:80) ──────┐   │
└─────────────────────────────────────────────────────────────┼───┘
                                                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ NODO 2 · Amazon Linux 2023                                      │
│  • Apache httpd (:80) + /server-status                          │
└─────────────────────────────────────────────────────────────────┘
```

## Contenido del repositorio

* [`Documentacion_Tecnica_SrPotato_AWS.pdf`](Documentacion_Tecnica_SrPotato_AWS.pdf): Documentación técnica completa con diagramas, pruebas y capturas.
* [`deploy_infra.sh`](deploy_infra.sh): Script Bash para desplegar automáticamente toda la infraestructura por SSH.
* [`README_DEPLOY.md`](README_DEPLOY.md): Guía detallada de parámetros y rutas de instalación.
* [`configs/`](configs/): Archivos de configuración reales de `nodo1_debian13` y `nodo2_al2023`.
* [`evidencias/`](evidencias/): Capturas de pantalla del balanceo entre nodos, dashboard `/telemetria.html` y `/goaccess.html`.

## Evidencias

| Nodo 1 (Debian 13) | Nodo 2 (Amazon Linux 2023) |
| :---: | :---: |
| ![Nodo 1](evidencias/web_2.png) | ![Nodo 2](evidencias/web_1.png) |

| Telemetría en vivo (`/telemetria.html`) | GoAccess en tiempo real (`/goaccess.html`) |
| :---: | :---: |
| ![Telemetría](evidencias/telemetria.png) | ![GoAccess](evidencias/goaccess.png) |

## Despliegue rápido

Consulta [`README_DEPLOY.md`](README_DEPLOY.md) para ver todos los parámetros. Ejemplo:

```bash
chmod +x deploy_infra.sh
./deploy_infra.sh \
  --dom srpotato.ddns.net \
  --email tu_correo@ejemplo.com \
  --n1-ip IP_PUBLICA_N1 --n1-priv IP_PRIVADA_N1 --n1-key ~/Escritorio/AWS.pem \
  --n2-ip IP_PUBLICA_N2 --n2-priv IP_PRIVADA_N2 --n2-key ~/Escritorio/Claves-apache.pem
```
