# centuria.py
# ============================================================
# Convierte el AccessControl TRANSFORMADO (salida del script principal)
# al formato "plantilla Centuria" y lo guarda SIEMPRE como:
#   /home/dgth/marcaciones/data/centuria.xlsx
#
# - Toma automáticamente el AccessControl__export_*.xlsx más reciente
# - Envía correo con centuria.xlsx adjunto
#
# Reglas:
# - Columnas: Tipo Documento, Número de documento, Fecha, Entrada, Salida
# - Entrada = primera marcación del día
# - Salida  = última marcación del día (o '---' si solo hay una)
# - Si no hay datos → archivo xlsx solo con headers
# ============================================================

from pathlib import Path
import re
import ssl
import smtplib
import pandas as pd
from datetime import datetime
from email.message import EmailMessage
import os


# =========================
# CONFIGURACIÓN RUTAS
# =========================
DATA_DIR = Path("/home/dgth/marcaciones/data")
PATTERN_TRANSFORMED = "AccessControl__export_*.xlsx"

OUTPUT_FILE = DATA_DIR / "centuria.xlsx"
PLACEHOLDER_SALIDA = "---"


# =========================
# CONFIG SMTP (CORREO)
# =========================
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USER = "ivan.porras1@unmsm.edu.pe"
SMTP_PASS = os.environ.get("SMTP_PASS", "cbge yyvx qkae ttlr")

MAIL_FROM = SMTP_USER
MAIL_FROM_NAME = "Centuria - Informe de Ejecución"
MAIL_TO = "dgth.txd@pucp.edu.pe"
MAIL_CC = "jcanalesa@pucp.edu.pe, melanny.lagunav@pucp.edu.pe, vegap.diego@pucp.edu.pe, oneyra@pucp.edu.pe, mjandradep@pucp.pe, IJPORRAS@pucp.edu.pe"


# =========================
# HELPERS
# =========================
def only_digits(x) -> str:
    if x is None or pd.isna(x):
        return ""
    s = str(x).strip()
    s = re.sub(r"\.0$", "", s)
    s = re.sub(r"[^\d]", "", s)
    return s

def infer_tipo_documento(numero: str) -> str:
    n = only_digits(numero)
    return "CE" if len(n) > 8 else "DNI"

def norm_fecha_ddmmyyyy(x) -> str:
    if x is None or pd.isna(x):
        return ""
    s = str(x).strip()
    if not s:
        return ""
    try:
        return datetime.strptime(s, "%d/%m/%Y").strftime("%d/%m/%Y")
    except Exception:
        dt = pd.to_datetime(s, errors="coerce", dayfirst=True)
        return "" if pd.isna(dt) else dt.strftime("%d/%m/%Y")

def norm_hora_hhmmss(x) -> str:
    if x is None or pd.isna(x):
        return ""
    s = str(x).strip()
    try:
        return datetime.strptime(s, "%H:%M:%S").strftime("%H:%M:%S")
    except Exception:
        try:
            return datetime.strptime(s, "%H:%M").strftime("%H:%M:%S")
        except Exception:
            dt = pd.to_datetime(s, errors="coerce")
            return "" if pd.isna(dt) else dt.strftime("%H:%M:%S")

def write_empty_xlsx_headers_only():
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(columns=[
        "Tipo Documento",
        "Número de documento",
        "Fecha",
        "Entrada",
        "Salida"
    ])
    df.to_excel(OUTPUT_FILE, index=False)

def find_latest_transformed_file() -> Path:
    files = sorted(
        DATA_DIR.glob(PATTERN_TRANSFORMED),
        key=lambda p: p.stat().st_mtime,
        reverse=True
    )
    if not files:
        raise FileNotFoundError(
            f"No se encontró ningún archivo {PATTERN_TRANSFORMED} en {DATA_DIR}"
        )
    return files[0]

def send_email_with_attachment(subject: str, body: str, attachment: Path):
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{MAIL_FROM_NAME} <{MAIL_FROM}>"
    msg["To"] = MAIL_TO
    if MAIL_CC:
        msg["Cc"] = MAIL_CC
    msg.set_content(body)

    if attachment.exists():
        data = attachment.read_bytes()
        msg.add_attachment(
            data,
            maintype="application",
            subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=attachment.name
        )

    recipients = []
    for part in (MAIL_TO or "").split(","):
        if part.strip():
            recipients.append(part.strip())
    for part in (MAIL_CC or "").split(","):
        if part.strip():
            recipients.append(part.strip())

    context = ssl.create_default_context()
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls(context=context)
        server.login(SMTP_USER, SMTP_PASS)
        server.send_message(msg, from_addr=MAIL_FROM, to_addrs=recipients)


# =========================
# MAIN
# =========================
input_transformed = find_latest_transformed_file()
print(f"📥 Usando transformado: {input_transformed.name}")

df = pd.read_excel(input_transformed, dtype=str)

# Caso SIN DATOS
if df is None or df.empty:
    write_empty_xlsx_headers_only()
    filas = 0
else:
    required = {"identificador_biometrico", "fecha", "hora"}
    if not required.issubset(df.columns):
        raise KeyError(f"Faltan columnas requeridas: {required}")

    df["identificador_biometrico"] = df["identificador_biometrico"].map(only_digits)
    df["fecha"] = df["fecha"].map(norm_fecha_ddmmyyyy)
    df["hora"] = df["hora"].map(norm_hora_hhmmss)

    df = df[
        df["identificador_biometrico"].ne("") &
        df["fecha"].ne("") &
        df["hora"].ne("")
    ].copy()

    df["_H"] = pd.to_datetime(df["hora"], format="%H:%M:%S", errors="coerce")
    df = df[df["_H"].notna()].copy()

    if df.empty:
        write_empty_xlsx_headers_only()
        filas = 0
    else:
        rows = []
        for (doc, fecha), g in df.groupby(["identificador_biometrico", "fecha"]):
            g = g.sort_values("_H")
            horas = g["hora"].tolist()
            rows.append({
                "Tipo Documento": infer_tipo_documento(doc),
                "Número de documento": doc,
                "Fecha": fecha,
                "Entrada": horas[0],
                "Salida": horas[-1] if len(horas) > 1 else PLACEHOLDER_SALIDA
            })

        out = pd.DataFrame(rows)
        out["_F"] = pd.to_datetime(out["Fecha"], format="%d/%m/%Y", errors="coerce")
        out = out.sort_values(["_F", "Número de documento"]).drop(columns="_F")
        out.to_excel(OUTPUT_FILE, index=False)
        filas = len(out)

# =========================
# CORREO
# =========================
subject = f"[Centuria] Archivo generado ({datetime.now().strftime('%d/%m/%Y %H:%M')})"
body = "\n".join([
    "Se generó el archivo para carga de marcaciones en Centuria.",
    "",
    f"- Archivo: {OUTPUT_FILE.name}",
    f"- Ruta: {OUTPUT_FILE}",
    f"- Filas: {filas}",
    f"- Fuente: {input_transformed.name}",
])

send_email_with_attachment(subject, body, OUTPUT_FILE)

print("✅ centuria.xlsx generado y correo enviado")
print("📍", OUTPUT_FILE)
