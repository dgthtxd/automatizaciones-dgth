# centuria_builder.py
# ============================================================
# Genera el archivo Centuria a partir de los datos YA PROCESADOS por el pipeline.
# CORREGIDO: Usa FECHA_LOGICA en lugar de MOVIMIENTO_DT.dt.date
# ACTUALIZADO: Usa Gmail API en lugar de SMTP
# ============================================================

from __future__ import annotations

from pathlib import Path
import re
import requests
import base64
import pandas as pd
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

from config import (
    FOLDER,
    GMAIL_REFRESH_TOKEN,
    GMAIL_CLIENT_ID,
    GMAIL_CLIENT_SECRET,
    MAIL_FROM,
    MAIL_FROM_NAME,
    MAIL_TO,
    MAIL_CC,
)

OUTPUT_FILE = FOLDER / "centuria.txt"
PLACEHOLDER_SALIDA = "---"


def only_digits(x) -> str:
    """Extrae solo dígitos de un string."""
    if x is None or pd.isna(x):
        return ""
    s = str(x).strip()
    s = re.sub(r"\.0$", "", s)
    s = re.sub(r"[^\d]", "", s)
    return s


def infer_tipo_documento(numero: str) -> str:
    """Infiere tipo de documento según longitud (DNI=8, CE>8)."""
    n = only_digits(numero)
    return "CE" if len(n) > 8 else "DNI"


def write_empty_txt_headers_only():
    """Crea archivo vacío con solo headers (separado por ;)."""
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    df0 = pd.DataFrame(columns=[
        "Tipo Documento",
        "Número de documento",
        "Fecha",
        "Entrada",
        "Salida",
    ])
    df0.to_csv(OUTPUT_FILE, index=False, sep=";", encoding="utf-8-sig")


def _get_gmail_access_token():
    """Obtiene un access token válido desde el refresh token usando OAuth2."""
    try:
        response = requests.post(
            "https://oauth2.googleapis.com/token",
            data={
                "refresh_token": GMAIL_REFRESH_TOKEN,
                "client_id": GMAIL_CLIENT_ID,
                "client_secret": GMAIL_CLIENT_SECRET,
                "grant_type": "refresh_token"
            },
            timeout=10
        )
        response.raise_for_status()
        return response.json()["access_token"]
    except Exception as e:
        print(f"   ❌ ERROR al obtener access token: {e}")
        raise


def send_email_with_attachment(subject: str, body: str, attachment: Path):
    """Envía correo con archivo adjunto (.txt) usando Gmail API."""
    print(f"📧 Enviando correo Centuria vía Gmail API: {subject}")
    
    # Crear mensaje MIME
    msg = MIMEMultipart()
    msg["Subject"] = subject
    msg["From"] = f"{MAIL_FROM_NAME} <{MAIL_FROM}>"
    msg["To"] = MAIL_TO
    if MAIL_CC:
        msg["Cc"] = MAIL_CC
    
    # Agregar cuerpo
    msg.attach(MIMEText(body, "plain", "utf-8"))
    
    # Agregar adjunto si existe
    if attachment.exists():
        with open(attachment, "rb") as f:
            part = MIMEBase("text", "plain")
            part.set_payload(f.read())
        
        encoders.encode_base64(part)
        part.add_header("Content-Disposition", f"attachment; filename= {attachment.name}")
        msg.attach(part)
        print(f"   ✅ Adjunto agregado: {attachment.name}")
    
    # Preparar destinatarios
    recipients = []
    for part in (MAIL_TO or "").split(","):
        if part.strip():
            recipients.append(part.strip())
    for part in (MAIL_CC or "").split(","):
        if part.strip():
            recipients.append(part.strip())
    
    print(f"   📨 Destinatarios: {', '.join(recipients)}")
    
    try:
        # Obtener access token
        access_token = _get_gmail_access_token()
        
        # Convertir mensaje a formato raw (base64url)
        raw_message = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        
        # Enviar usando Gmail API
        response = requests.post(
            "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json"
            },
            json={"raw": raw_message},
            timeout=30
        )
        
        if response.status_code == 200:
            print(f"   ✅ Correo Centuria enviado exitosamente vía Gmail API\n")
        else:
            print(f"   ❌ ERROR al enviar correo Centuria: {response.status_code} - {response.text}\n")
            raise Exception(f"Gmail API error: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"   ❌ ERROR al enviar correo Centuria: {e}\n")
        raise


def generate_centuria_file(df_events: pd.DataFrame, desde, hasta):
    """
    Genera centuria.xlsx desde df_events procesado.
    df_events tiene: ID_KEY, MOVIMIENTO_DT, FECHA_LOGICA, ID_ORIG, APELLIDOS, NOMBRES
    """
    print(f"📋 Generando Centuria con {len(df_events)} eventos...")
    
    if df_events is None or df_events.empty:
        print("⚠️ Sin datos para Centuria")
        write_empty_txt_headers_only()
        send_email_with_attachment(
            f"[Centuria] Archivo vacío ({datetime.now().strftime('%d/%m/%Y')})",
            f"No hay datos.\n- Archivo: {OUTPUT_FILE.name}\n- Ruta: {OUTPUT_FILE}",
            OUTPUT_FILE
        )
        return
    
    # Agrupar por (ID_ORIG, FECHA_LOGICA) → entrada=min, salida=max
    df_work = df_events.copy()
    df_work["hora"] = df_work["MOVIMIENTO_DT"].dt.strftime("%H:%M:%S")
    
    rows = []
    for (doc, fecha), g in df_work.groupby(["ID_ORIG", "FECHA_LOGICA"]):
        g = g.sort_values("MOVIMIENTO_DT")
        entrada = g.iloc[0]["hora"]
        salida = PLACEHOLDER_SALIDA if len(g) == 1 else g.iloc[-1]["hora"]
        
        rows.append({
            "Tipo Documento": infer_tipo_documento(doc),
            "Número de documento": doc,
            "Fecha": fecha.strftime("%d/%m/%Y"),
            "Entrada": entrada,
            "Salida": salida,
        })
    
    df_out = pd.DataFrame(rows)
    df_out["_F"] = pd.to_datetime(df_out["Fecha"], format="%d/%m/%Y", errors="coerce")
    df_out = df_out.sort_values(["_F", "Número de documento"]).drop(columns="_F")
    df_out.to_csv(OUTPUT_FILE, index=False, sep=";", encoding="utf-8-sig")
    
    print(f"✅ Centuria generado: {len(df_out)} filas")
    
    send_email_with_attachment(
        f"[Centuria] Archivo generado ({desde.strftime('%d/%m')}-{hasta.strftime('%d/%m')})",
        f"Archivo Centuria generado.\n- Filas: {len(df_out)}\n- Rango: {desde.strftime('%d/%m/%Y')} a {hasta.strftime('%d/%m/%Y')}",
        OUTPUT_FILE
    )


def run():
    """
    Función legacy mantenida por compatibilidad.
    ADVERTENCIA: Esta función no debe usarse más, ya que no aplica las reglas de madrugada.
    Usar generate_centuria_file() en su lugar.
    """
    print("⚠️ ADVERTENCIA: run() es obsoleto, usar generate_centuria_file() desde pipeline")
    raise NotImplementedError(
        "Usar generate_centuria_file(df_events, desde, hasta) en lugar de run()"
    )


if __name__ == "__main__":
    print("❌ Este script no debe ejecutarse directamente.")
    print("   Debe ser llamado desde pipeline.py con generate_centuria_file()")
    run()
