# SrPotato Cloud · Infraestructura Web Distribuida en AWS

[![CI](https://github.com/Mr-Folio/srpotato-aws-infra/actions/workflows/ci.yml/badge.svg)](https://github.com/Mr-Folio/srpotato-aws-infra/actions/workflows/ci.yml)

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

## Integración Continua (CI)

El workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml) se ejecuta automáticamente en cada `push` y `pull_request` sobre `main` (y manualmente mediante `workflow_dispatch`) con los siguientes checks:

* **Bash & Repo Integrity**: sintaxis de `deploy_infra.sh` (`bash -n`), `shellcheck`, smoke tests de parámetros CLI, comprobación de archivos requeridos en `configs/` e higiene de secretos.
* **Python Telemetry Tests**: compilación y tests unitarios (`unittest`) para `telemetry_api.py`.
* **Validate Nodo 1 Configs**: verificación real de Nginx (`nginx -t`), Varnish (`varnishd -C`), Apache2 (`apache2ctl configtest`) y unidades `systemd`.
* **Validate Nodo 2 Configs**: verificación real de Apache `httpd -t` dentro del contenedor oficial `amazonlinux:2023`.
* **Validate Web Assets**: validación de sintaxis JavaScript (`node --check`), estructura HTML y CSS.

Para ejecutar los tests unitarios de telemetría en local:

```bash
python3 -m unittest discover -s tests -v
```
