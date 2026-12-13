# Automatizaciones DGTH — Repositorio de Procesos y Scripts Python

## 1. Descripción General
Repositorio oficial de los scripts y módulos de automatización en Python de la Dirección General de Gestión del Talento Humano (DGTH), ejecutados sobre el servidor Linux (`/home/dgth/`).

> **Nota de Auditoría y Control de Versiones:** Este repositorio fue reorganizado a partir del respaldo histórico del servidor (`v1.0.0-inicial`) para separar el código fuente productivo de los datos operativos, archivos multimedia, binarios y configuraciones del sistema operativo.

---

## 2. Estructura de Módulos del Repositorio

| Módulo / Carpeta | Propósito Operativo |
| :--- | :--- |
| **`sira/`** | Pipelines de procesamiento y carga masiva de `practicantes/` (PEAS) y `administrativos/` (DP) hacia Kissflow / SIRA. |
| **`activos/`** | Extracción y consolidación de nómina y personal activo. |
| **`alta/`** | Automatización de procesos de alta de personal. |
| **`boletas_pago/`** | Procesamiento y gestión automatizada de boletas de pago. |
| **`cuenta/`** | Gestión y validación automatizada de cuentas institucionales. |
| **`marcaciones/`** | Procesamiento de registros de asistencia, marcaciones y casos especiales. |
| **`nacionalidad/`** | Validación y actualización de registros de nacionalidad. |
| **`odbc/`** | Scripts de consulta y extracción vía conectores ODBC. |
| **`renovaciones_practicantes/`** | Gestión automatizada de renovaciones de convenios de practicantes. |
| **`tests/`** | Scripts de prueba y validación de navegadores (`test_selenium.py`, `test_playwright.py`). |

---

## 3. Reglas de Gobierno, Seguridad y Versionado

1. **Separación de Datos y Código:** Prohibido subir archivos de datos (`.xlsx`, `.csv`, `.pdf`), capturas de pantalla, videos, credenciales (`.env`, `.odbc.ini`) o binarios (`chromedriver`, `bin/`) al repositorio. Todo dato operativo vive en almacenamiento controlado fuera de Git.
2. **Protección de Rama Principal (`main`):** Los cambios se integran mediante Pull Requests revisados, siguiendo el formato de commit `<proceso>: <descripción del cambio>`.
3. **Respaldo Automatizado (n8n v2):** El flujo de respaldo del servidor (`Backup SSH a Github`) no realiza `git add .` sobre `/home/dgth` ni empuja directo a `main`; monitorea únicamente el directorio de código y reporta cambios pendientes.
4. **Controladores y Entorno:** Los controladores web (`chromedriver`) y dependencias Python se instalan directamente en el entorno virtual del servidor (`/home/dgth/venv`) mediante `requirements.txt`.

---

## 4. Requisitos e Instalación en Servidor
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt