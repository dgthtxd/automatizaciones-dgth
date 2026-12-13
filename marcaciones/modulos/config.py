# config.py
from pathlib import Path
import os
from datetime import datetime

# =========================
# CONFIGURACIÓN (LINUX)
# =========================
FOLDER = Path("/home/dgth/marcaciones/data")
PATTERN = "AccessControl__export_*.xlsx"

# ✅ Listado de personal activo (RH Nube)
BASE_ACTIVOS = FOLDER / "CARGAR MARCACIONES MANUALES.xlsx"

# ✅ Checkpoint
CHECKPOINT_FILE = Path("/home/dgth/marcaciones/script/checkpoint_marcaciones.json")

# Carpeta para copias (bruto/transformado) a adjuntar
ATTACH_OUT_DIR = Path("/home/dgth/marcaciones/output")
ATTACH_OUT_DIR.mkdir(parents=True, exist_ok=True)

# =========================
# CONFIG GMAIL API (OAUTH2)
# =========================
# Credenciales OAuth2 para Gmail API
GMAIL_REFRESH_TOKEN = ""
GMAIL_CLIENT_ID = ""
GMAIL_CLIENT_SECRET = ""

MAIL_FROM  = "dgth.txd@pucp.edu.pe"
MAIL_FROM_NAME = "Marcaciones"
MAIL_TO    = "dgth.txd@pucp.edu.pe"
MAIL_CC    = "vegap.diego@pucp.edu.pe, oneyra@pucp.edu.pe, mjandradep@pucp.pe, melanny.lagunav@pucp.edu.pe"
MAIL_CC_ALERTAS = MAIL_CC + ", cctv@pucp.edu.pe, jandiav@pucp.edu.pe, mtume@pucp.edu.pe, jgcco@pucp.edu.pe"

# =========================
# CONFIG MADRUGADA
# =========================
HORA_TOPE_MADRUGADA = datetime.strptime("05:00:00", "%H:%M:%S").time()

# =========================
# CENTURIA OUTPUT
# =========================
CENTURIA_OUTPUT_FILE = FOLDER / "centuria.txt"
CENTURIA_PLACEHOLDER_SALIDA = "---"
CENTURIA_MAIL_SUBJECT_PREFIX = "[Centuria]"
