# mailer.py
from __future__ import annotations

import requests
import base64
from pathlib import Path
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime

from config import (
    GMAIL_REFRESH_TOKEN, GMAIL_CLIENT_ID, GMAIL_CLIENT_SECRET,
    MAIL_FROM, MAIL_FROM_NAME, MAIL_TO, MAIL_CC, MAIL_CC_ALERTAS
)


def _get_gmail_access_token():
    """
    Obtiene un access token válido desde el refresh token usando OAuth2.
    El refresh token NO expira, así que siempre funcionará.
    """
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


def _send_email(subject: str, body: str, attachments=None, cc_override: str = None):
    """
    Envío de correo usando Gmail API (OAuth2) con adjuntos opcionales.
    attachments: list[Path] o list[str]
    cc_override: si se pasa, reemplaza MAIL_CC para este envío.
    """
    print(f"📧 Intentando enviar correo vía Gmail API: {subject}")

    cc = cc_override if cc_override is not None else MAIL_CC

    # Crear el mensaje MIME
    msg = MIMEMultipart()
    msg["Subject"] = subject
    msg["From"] = f"{MAIL_FROM_NAME} <{MAIL_FROM}>"
    msg["To"] = MAIL_TO
    if cc:
        msg["Cc"] = cc

    # Agregar cuerpo del mensaje
    msg.attach(MIMEText(body, "plain", "utf-8"))

    # Agregar adjuntos si existen
    if attachments:
        for p in attachments:
            p = Path(p)
            if not p.exists():
                print(f"   ⚠️ Adjunto no encontrado: {p}")
                continue
            
            # Leer el archivo y adjuntarlo
            with open(p, "rb") as f:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(f.read())
            
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                f"attachment; filename= {p.name}"
            )
            msg.attach(part)
            print(f"   ✅ Adjunto agregado: {p.name}")

    # Preparar lista de destinatarios
    recipients = []
    for part in (MAIL_TO or "").split(","):
        if part.strip():
            recipients.append(part.strip())
    for part in (cc or "").split(","):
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
            print(f"   ✅ Correo enviado exitosamente vía Gmail API\n")
        else:
            print(f"   ❌ ERROR al enviar correo: {response.status_code} - {response.text}\n")
            raise Exception(f"Gmail API error: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"   ❌ ERROR al enviar correo: {e}\n")
        raise


def send_out_alerts_email(df_cross, df_out_madrugada, df_dash, desde, hasta, hora_tope):
    """CORREO COMBINADO: A) cruza D→D+1, B) salidas madrugada, C) salidas con '-'."""
    # Si no hay ningún dato, no enviar correo
    if ((df_cross is None or df_cross.empty) and 
        (df_out_madrugada is None or df_out_madrugada.empty) and
        (df_dash is None or df_dash.empty)):
        return

    lines = []
    lines.append("")
    lines.append("Se identificaron casos especiales de marcación en el padrón de ACTIVOS.")
    lines.append(f"Rango analizado (por ENTRADA): {desde.strftime('%d/%m/%Y')} a {hasta.strftime('%d/%m/%Y')}")
    lines.append("")

    if df_cross is not None and not df_cross.empty:
        lines.append("A) ENTRADA día D y SALIDA día D+1")
        lines.append(f"Total: {len(df_cross)} persona(s)")
        lines.append("")
        df_cross = df_cross.sort_values(["DIA_IN", "NOMBRE_DISPLAY", "ID_ORIG"]).copy()
        for _, r in df_cross.iterrows():
            d_in = r.get("DIA_IN")
            d_out = r.get("DIA_OUT")
            d_in_s = d_in.strftime("%d/%m/%Y") if hasattr(d_in, "strftime") else str(d_in)
            d_out_s = d_out.strftime("%d/%m/%Y") if hasattr(d_out, "strftime") else str(d_out)
            id_orig = str(r.get("ID_ORIG", "")).strip()
            nombre = str(r.get("NOMBRE_DISPLAY", "")).strip()
            in_dt = r.get("MIN_IN_D", None)
            out_dt = r.get("MAX_OUT_D1", None)
            in_h = in_dt.strftime("%H:%M:%S") if hasattr(in_dt, "strftime") else ""
            out_h = out_dt.strftime("%H:%M:%S") if hasattr(out_dt, "strftime") else ""
            sede_e  = str(r.get("SEDE_ENTRADA",  "") or "").strip()
            puesto_e = str(r.get("PUESTO_ENTRADA", "") or "").strip()
            sede_s  = str(r.get("SEDE_SALIDA",   "") or "").strip()
            puesto_s = str(r.get("PUESTO_SALIDA",  "") or "").strip()
            lines.append(f"- {d_in_s}→{d_out_s} | {nombre} | ID: {id_orig}")
            lines.append(f"  Entrada: {in_h}  Sede: {sede_e}  Puesto: {puesto_e}")
            lines.append(f"  Salida:  {out_h}  Sede: {sede_s}  Puesto: {puesto_s}")
        lines.append("")
    else:
        lines.append("A) ENTRADA día D y SALIDA día D+1: Sin casos")
        lines.append("")

    if df_out_madrugada is not None and not df_out_madrugada.empty:
        lines.append(f"B) SALIDA en madrugada (<= {hora_tope.strftime('%H:%M:%S')})")
        lines.append(f"Total: {len(df_out_madrugada)} persona(s)")
        lines.append("")
        df_out_madrugada = df_out_madrugada.sort_values(["DIA_OUT", "NOMBRE_DISPLAY", "ID_ORIG"]).copy()
        for _, r in df_out_madrugada.iterrows():
            d_out = r.get("DIA_OUT")
            d_out_s = d_out.strftime("%d/%m/%Y") if hasattr(d_out, "strftime") else str(d_out)
            id_orig = str(r.get("ID_ORIG", "")).strip()
            nombre = str(r.get("NOMBRE_DISPLAY", "")).strip()
            in_dt = r.get("MIN_IN_RANGE", None)
            out_dt = r.get("MAX_OUT_MADRUGADA", None)
            in_h = in_dt.strftime("%H:%M:%S") if hasattr(in_dt, "strftime") else ""
            out_h = out_dt.strftime("%H:%M:%S") if hasattr(out_dt, "strftime") else ""
            sede_e  = str(r.get("SEDE_ENTRADA",  "") or "").strip()
            puesto_e = str(r.get("PUESTO_ENTRADA", "") or "").strip()
            sede_s  = str(r.get("SEDE_SALIDA",   "") or "").strip()
            puesto_s = str(r.get("PUESTO_SALIDA",  "") or "").strip()
            lines.append(f"- {d_out_s} | {nombre} | ID: {id_orig}")
            lines.append(f"  Entrada: {in_h}  Sede: {sede_e}  Puesto: {puesto_e}")
            lines.append(f"  Salida:  {out_h}  Sede: {sede_s}  Puesto: {puesto_s}")
        lines.append("")
    else:
        lines.append(f"B) SALIDA en madrugada (<= {hora_tope.strftime('%H:%M:%S')}): Sin casos")
        lines.append("")

    if df_dash is not None and not df_dash.empty:
        lines.append("C) SALIDA con '-' (marcación incompleta)")
        lines.append(f"Total: {len(df_dash)} persona(s)")
        lines.append("")
        df_dash = df_dash.sort_values(["FECHA_IN", "NOMBRE_DISPLAY", "ID_ORIG"]).copy()
        for _, r in df_dash.iterrows():
            id_orig = str(r.get("ID_ORIG", "")).strip()
            nombre = str(r.get("NOMBRE_DISPLAY", "")).strip()
            fecha_in = r.get("FECHA_IN", None)
            fecha_str = fecha_in.strftime("%d/%m/%Y") if hasattr(fecha_in, "strftime") else str(fecha_in)
            in_dt = r.get("MIN_IN", None)
            in_hora = in_dt.strftime("%H:%M:%S") if hasattr(in_dt, "strftime") else ""
            sede_e  = str(r.get("SEDE_ENTRADA",  "") or "").strip()
            puesto_e = str(r.get("PUESTO_ENTRADA", "") or "").strip()
            lines.append(f"- {fecha_str} | {nombre} | ID: {id_orig}   Entrada: {in_hora}  Sede: {sede_e}  Puesto: {puesto_e}  | Salida: '-'")
        lines.append("")
        lines.append("Nota: Si un (ID, día) tiene '-' en salida dentro del rango, NO se exporta salida para ese día (solo entrada).")
        lines.append("")
    else:
        lines.append("C) SALIDA con '-' (marcación incompleta): Sin casos")
        lines.append("")

    subject = f"[Alertas especiales] Rango analizado ({desde.strftime('%d/%m')}-{hasta.strftime('%d/%m')})"
    _send_email(subject, "\n".join(lines), cc_override=MAIL_CC_ALERTAS)

def send_processed_counts_email(df_export, desde, hasta, raw_path: Path, transformed_path: Path, base_activos_path: Path):
    """
    CORREO GENERAL (a todos):
      - Total de marcaciones procesadas
      - Detalle por fecha (según df_export)
      - Adjunta SOLO transformado + BASE_ACTIVOS (SIN archivo bruto)
    """
    if df_export is None or df_export.empty:
        return

    counts = df_export["fecha"].astype(str).value_counts(dropna=False).to_dict()

    def _parse_ddmmyyyy(s):
        try:
            return datetime.strptime(str(s), "%d/%m/%Y")
        except Exception:
            return datetime.max

    ordered_dates = sorted(counts.keys(), key=_parse_ddmmyyyy)
    total = len(df_export)

    lines = []
    lines.append("Resumen de marcaciones procesadas (según AccessControl transformado).")
    lines.append(f"Rango procesado (por ENTRADA): {desde.strftime('%d/%m/%Y')} a {hasta.strftime('%d/%m/%Y')}")
    lines.append("")
    lines.append(f"TOTAL marcaciones (filas exportadas): {total}")
    lines.append("")
    lines.append("Detalle por fecha (export):")
    for d in ordered_dates:
        lines.append(f"- {d}: {counts[d]} marcación(es)")

    lines.append("")
    lines.append("Adjuntos:")
    lines.append(f"- Transformado: {transformed_path.name}")
    if base_activos_path and base_activos_path.exists():
        lines.append(f"- Activos (RH Nube): {base_activos_path.name}")

    subject = f"[Informe] Total procesado y detalle por fecha ({desde.strftime('%d/%m')}–{hasta.strftime('%d/%m')})"
    # YA NO incluye raw_path - solo transformado y activos
    attaches = [transformed_path]
    if base_activos_path and base_activos_path.exists():
        attaches.append(base_activos_path)
    _send_email(subject, "\n".join(lines), attachments=attaches)


def send_raw_file_to_boss(df_export, desde, hasta, raw_path: Path):
    """
    CORREO EXCLUSIVO AL JEFE (IJPORRAS@pucp.edu.pe):
      - Envía el archivo AccessControl BRUTO
      - Solo para revisión interna
    """
    if df_export is None or df_export.empty:
        return
    
    if not raw_path or not raw_path.exists():
        print("   ⚠️ Archivo bruto no encontrado, no se envía correo al jefe")
        return

    total = len(df_export)
    
    lines = []
    lines.append("Archivo AccessControl BRUTO para revisión interna.")
    lines.append("")
    lines.append(f"Rango procesado (por ENTRADA): {desde.strftime('%d/%m/%Y')} a {hasta.strftime('%d/%m/%Y')}")
    lines.append(f"Total marcaciones procesadas: {total}")
    lines.append("")
    lines.append("Este correo contiene el archivo bruto exportado del sistema AccessControl")
    lines.append("para su revisión y archivo interno.")
    lines.append("")
    lines.append("Adjunto:")
    lines.append(f"- Bruto: {raw_path.name}")

    subject = f"[Archivo Liderman] AccessControl ({desde.strftime('%d/%m')}–{hasta.strftime('%d/%m')})"
    
    # Enviar SOLO al jefe - sin CC
    print(f"📧 Enviando archivo bruto SOLO al jefe (IJPORRAS@pucp.edu.pe)")
    
    # Crear mensaje especial solo para el jefe
    msg = MIMEMultipart()
    msg["Subject"] = subject
    msg["From"] = f"{MAIL_FROM_NAME} <{MAIL_FROM}>"
    msg["To"] = "dgth.txd@pucp.edu.pe"  # SOLO al jefe
    # SIN CC - este correo es privado
    
    msg.attach(MIMEText("\n".join(lines), "plain", "utf-8"))
    
    # Adjuntar archivo bruto
    with open(raw_path, "rb") as f:
        part = MIMEBase("application", "octet-stream")
        part.set_payload(f.read())
    
    encoders.encode_base64(part)
    part.add_header("Content-Disposition", f"attachment; filename= {raw_path.name}")
    msg.attach(part)
    print(f"   ✅ Adjunto agregado: {raw_path.name}")
    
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
            print(f"   ✅ Archivo bruto enviado exitosamente al jefe\n")
        else:
            print(f"   ❌ ERROR al enviar archivo bruto: {response.status_code} - {response.text}\n")
            raise Exception(f"Gmail API error: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"   ❌ ERROR al enviar archivo bruto al jefe: {e}\n")
        raise

def _send_raw_file_to_boss_no_data(raw_path: Path, hoy):
    """
    Función auxiliar: Envía archivo bruto al jefe cuando NO hay datos para procesar.
    """
    lines = []
    lines.append("Archivo AccessControl BRUTO para revisión interna.")
    lines.append("")
    lines.append(f"Fecha de ejecución: {hoy.strftime('%d/%m/%Y')}")
    lines.append("")
    lines.append("NOTA: No hubo datos nuevos para procesar en esta ejecución.")
    lines.append("Este archivo bruto corresponde a la exportación del sistema AccessControl")
    lines.append("para archivo y revisión interna.")
    lines.append("")
    lines.append("Adjunto:")
    lines.append(f"- Bruto: {raw_path.name}")

    subject = f"[Archivo Liderman] Sin datos nuevos ({hoy.strftime('%d/%m/%Y')})"
    
    print(f"📧 Enviando archivo bruto SOLO al jefe (sin datos) - IJPORRAS@pucp.edu.pe")
    
    # Crear mensaje especial solo para el jefe
    msg = MIMEMultipart()
    msg["Subject"] = subject
    msg["From"] = f"{MAIL_FROM_NAME} <{MAIL_FROM}>"
    msg["To"] = "dgth.txd@pucp.edu.pe"
    
    msg.attach(MIMEText("\n".join(lines), "plain", "utf-8"))
    
    # Adjuntar archivo bruto
    with open(raw_path, "rb") as f:
        part = MIMEBase("application", "octet-stream")
        part.set_payload(f.read())
    
    encoders.encode_base64(part)
    part.add_header("Content-Disposition", f"attachment; filename= {raw_path.name}")
    msg.attach(part)
    print(f"   ✅ Adjunto agregado: {raw_path.name}")
    
    try:
        access_token = _get_gmail_access_token()
        raw_message = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        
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
            print(f"   ✅ Archivo bruto enviado exitosamente al jefe\n")
        else:
            print(f"   ❌ ERROR al enviar archivo bruto: {response.status_code} - {response.text}\n")
            
    except Exception as e:
        print(f"   ⚠️ Error al enviar archivo bruto al jefe (no crítico): {e}\n")


def send_no_data_email_with_attachments(last_processed, min_available, max_available, hoy, raw_path: Path, transformed_path: Path, base_activos_path: Path, input_path=None):
    """
    CORREO GENERAL: Sin datos (no hay días para procesar)
    - Adjunta SOLO TRANSFORMADO (plantilla en blanco) + BASE_ACTIVOS
    - El archivo BRUTO se envía en correo separado solo al jefe
    - No actualiza checkpoint (eso lo hace el main)
    """
    lp = last_processed.strftime("%d/%m/%Y") if last_processed else "None"

    lines = []
    lines.append("Ejecución completada: SIN DATOS para procesar (no hubo nuevas fechas de entrada en el rango).")
    lines.append("")
    lines.append("Resumen:")
    lines.append(f"- Checkpoint (último día procesado): {lp}")
    lines.append(f"- Mín fecha disponible (IN) en archivo: {min_available.strftime('%d/%m/%Y')}")
    lines.append(f"- Máx fecha disponible (IN) en archivo: {max_available.strftime('%d/%m/%Y')}")
    lines.append(f"- Hoy (servidor): {hoy.strftime('%d/%m/%Y')}")
    if input_path:
        lines.append(f"- Archivo evaluado: {Path(input_path).name}")
    lines.append("")
    lines.append("Acción:")
    lines.append("- Se generó un archivo TRANSFORMADO en formato plantilla (en blanco) para carga de marcaciones.")
    lines.append("")
    lines.append("Adjuntos:")
    lines.append(f"- Transformado (plantilla en blanco): {transformed_path.name}")
    if base_activos_path and base_activos_path.exists():
        lines.append(f"- Activos (RH Nube): {base_activos_path.name}")
    lines.append("")
    lines.append("Nota: El checkpoint NO fue actualizado, ya que no se procesó ningún día nuevo.")

    subject = f"[Marcaciones] Sin datos ({hoy.strftime('%d/%m/%Y')})"
    # YA NO incluye raw_path - solo transformado y activos
    attaches = [transformed_path]
    if base_activos_path and base_activos_path.exists():
        attaches.append(base_activos_path)
    _send_email(subject, "\n".join(lines), attachments=attaches)
    
    # Enviar archivo bruto SOLO al jefe en correo separado
    if raw_path and raw_path.exists():
        _send_raw_file_to_boss_no_data(raw_path, hoy)
