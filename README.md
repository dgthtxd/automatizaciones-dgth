# Automatizaciones DGTH — Repositorio de Procesos y Scripts Python

## 1. Descripción General
Repositorio oficial de los scripts y módulos de automatización en Python de la Dirección General de Gestión del Talento Humano (DGTH), ejecutados sobre el servidor Linux (`/home/dgth/`).

> **Nota de Auditoría y Control de Versiones:** Este repositorio fue reorganizado a partir del respaldo histórico del servidor (`v1.0.0-inicial`) para separar el código fuente productivo de los datos operativos, archivos multimedia, binarios y configuraciones del sistema operativo.

---

## 2. Estructura de Módulos del Repositorio

```text
automatizaciones-dgth/
├── activos/script/                  # Extracción, scraping (Fabric/web) y transformación de personal activo
├── alta/script/                     # Flujo RPA paso a paso (paso_01 a paso_10) para alta de personal
├── boletas_pago/script/             # Gestión y procesamiento automatizado de boletas de pago
├── cuenta/script/                   # Gestión, validación y grabación de flujo de cuentas institucionales
├── marcaciones/
│   ├── modulos/                     # Lógica modular (Centuria, exportación, checkpoints, correo)
│   └── script/                      # Ejecución principal, Liderman y carga a Centuria
├── nacionalidad/script/             # Validación y actualización de registros de nacionalidad
├── odbc/script/                     # Consultas vía ODBC y sincronización con NocoDB / dependientes
├── renovaciones_practicantes/scripts/ # Consolidación de históricos y renovación de convenios PEA
├── sira/
│   ├── administrativos/script/      # Carga masiva DP y sincronización Fabric/SIRA
│   └── practicantes/script/         # Procesamiento PEA y consolidación histórica para SIRA
├── tags/                            # Scripts de prueba de navegación (test-playwright.py, test-selenium.py)
├── .gitignore                       # Exclusión de datos (PII), credenciales, logs y binarios
├── requirements.txt                 # Dependencias Python del entorno
└── readme.md                        # Documentación general del repositorio
```

| Módulo / Carpeta | Scripts Principales | Propósito Operativo |
| :--- | :--- | :--- |
| **`activos/script/`** | `scraping_fabric.py`, `scraping_activos.py`, `Transformacion.py`, `carpeta.py` | Extracción y consolidación de nómina y personal activo desde Fabric y portales web. |
| **`alta/script/`** | `main.py`, `browser.py`, `paso_01_login.py` … `paso_10_final.py` | Automatización RPA secuencial para el registro de alta de personal. |
| **`boletas_pago/script/`** | *(En migración / mantenimiento)* | Procesamiento y gestión automatizada de boletas de pago. |
| **`cuenta/script/`** | `main.py`, `actions.py`, `browser.py`, `recorder.py` | Gestión y validación automatizada de cuentas institucionales. |
| **`marcaciones/`** | `modulos/main.py`, `pipeline.py`, `script/centuria.py`, `liderman.py` | Procesamiento de registros de asistencia, marcaciones y carga en Centuria. |
| **`nacionalidad/script/`** | `nacionalidad.py` | Validación y actualización de registros de nacionalidad. |
| **`odbc/script/`** | `BD.py`, `dataset.py`, `nocodb.py`, `personal_dependientes.py` | Scripts de consulta vía conectores ODBC y sincronización con NocoDB. |
| **`renovaciones_practicantes/scripts/`** | `Activos.py`, `PEA.py`, `Union historico 04-08.py` | Gestión automatizada de renovaciones de convenios de practicantes. |
| **`sira/`** | `administrativos/script/Subida masiva DP.py`, `practicantes/script/PEA.py` | Pipelines de procesamiento y carga masiva de practicantes y administrativos hacia SIRA. |
| **`tags/`** | `test-playwright.py`, `test-selenium.py` | Scripts de prueba y validación de controladores de navegador. |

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
```
