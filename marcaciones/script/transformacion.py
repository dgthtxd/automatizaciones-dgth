from pathlib import Path
import re
import os
import ssl
import smtplib
import json
import shutil
from email.message import EmailMessage

import numpy as np
import pandas as pd
from datetime import datetime, timedelta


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
# CONFIG SMTP (CORREO)
# =========================
SMTP_HOST  = "smtp.gmail.com"
SMTP_PORT  = 587
SMTP_USER  = "ivan.porras1@unmsm.edu.pe"
SMTP_PASS  = os.environ.get("SMTP_PASS", "cbge yyvx qkae ttlr")  # ideal: solo env var

MAIL_FROM  = SMTP_USER
MAIL_FROM_NAME = "Informe de Ejecución"
MAIL_TO    = "dgth.txd@pucp.edu.pe"
MAIL_CC    = "jcanalesa@pucp.edu.pe, melanny.lagunav@pucp.edu.pe, vegap.diego@pucp.edu.pe, oneyra@pucp.edu.pe, mjandradep@pucp.pe, IJPORRAS@pucp.edu.pe"

# =========================
# CONFIG MADRUGADA
# =========================
HORA_TOPE_MADRUGADA = datetime.strptime("07:00:00", "%H:%M:%S").time()


# =========================
# CHECKPOINT (helpers)
# =========================
def read_checkpoint():
    """Lee el checkpoint. Si no existe, last_processed_date=None"""
    if not CHECKPOINT_FILE.exists():
        return {"last_processed_date": None}
    with open(CHECKPOINT_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def write_checkpoint(last_processed_date, status="OK"):
    """Guarda checkpoint con fecha lógica (date o datetime) y last_run del servidor."""
    if hasattr(last_processed_date, "date"):  # datetime
        d = last_processed_date.date()
    else:  # date
        d = last_processed_date

    data = {
        "last_processed_date": d.strftime("%Y-%m-%d"),
        "last_run": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status": status
    }
    CHECKPOINT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(CHECKPOINT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# =========================
# FUNCIONES AUXILIARES
# =========================
def parse_fecha(x):
    """Intenta parsear varios formatos. Si no puede, devuelve pd.NaT."""
    for fmt in (
        "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M",
        "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",
        "%m/%d/%Y %H:%M:%S", "%m/%d/%Y %H:%M"
    ):
        try:
            return datetime.strptime(str(x).strip(), fmt)
        except Exception:
            continue
    return pd.NaT

def id_digits(x):
    """Deja solo dígitos."""
    if pd.isna(x):
        return ""
    s = str(x).strip()
    s = re.sub(r"\.0$", "", s)
    s = re.sub(r"\s+", "", s)
    s = re.sub(r"[^\d]", "", s)
    return s

def id_key(x):
    """Key robusta: solo dígitos y sin ceros a la izquierda (077.. == 77..)."""
    s = id_digits(x)
    s2 = s.lstrip("0")
    return s2 if s2 != "" else s

def find_col(candidates, columns):
    """Busca columna por candidatos (case-insensitive)."""
    cols_upper = {c.strip().upper(): c for c in columns}
    for cand in candidates:
        key = cand.strip().upper()
        if key in cols_upper:
            return cols_upper[key]
    return None

def split_nombre(full):
    """Convierte 'APELLIDOS, NOMBRES' o texto libre en (apellidos, nombres)."""
    if pd.isna(full):
        return (np.nan, np.nan)
    s = str(full).strip()
    if "," in s:
        ap, nom = s.split(",", 1)
        return (ap.strip(), nom.strip())
    parts = s.split()
    if len(parts) >= 4:
        ap = " ".join(parts[:2])
        nom = " ".join(parts[2:])
    elif len(parts) == 3:
        ap = " ".join(parts[:2])
        nom = parts[2]
    elif len(parts) == 2:
        ap, nom = parts[0], parts[1]
    elif len(parts) == 1:
        ap, nom = parts[0], ""
    else:
        ap, nom = "", ""
    return (ap, nom)

def is_dash_out(raw):
    """True si OUT es '-'."""
    if pd.isna(raw):
        return False
    return str(raw).strip() == "-"

def _time_to_td(t: datetime.time) -> pd.Timedelta:
    return pd.to_timedelta(t.strftime("%H:%M:%S"))

def series_time_since_midnight(dt_series: pd.Series) -> pd.Series:
    """Timedelta desde medianoche para cada datetime."""
    return dt_series.dt.floor("S") - dt_series.dt.normalize()

def _send_email(subject: str, body: str, attachments=None):
    """
    Envío de correo (TLS) con adjuntos opcionales.
    attachments: list[Path] o list[str]
    """
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{MAIL_FROM_NAME} <{MAIL_FROM}>"
    msg["To"] = MAIL_TO
    if MAIL_CC:
        msg["Cc"] = MAIL_CC
    msg.set_content(body)

    if attachments:
        for p in attachments:
            p = Path(p)
            if not p.exists():
                continue
            data = p.read_bytes()
            msg.add_attachment(
                data,
                maintype="application",
                subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                filename=p.name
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
        server.ehlo()
        server.starttls(context=context)
        server.login(SMTP_USER, SMTP_PASS)
        server.send_message(msg, from_addr=MAIL_FROM, to_addrs=recipients)

def make_blank_export_template() -> pd.DataFrame:
    """Plantilla vacía para carga de marcaciones (mismas columnas del export final)."""
    return pd.DataFrame({
        "identificador_biometrico": pd.Series(dtype="object"),
        "apellidos": pd.Series(dtype="object"),
        "nombres": pd.Series(dtype="object"),
        "fecha": pd.Series(dtype="object"),
        "hora": pd.Series(dtype="object"),
        "serie_dispositivo": pd.Series(dtype="object"),
        "temperatura": pd.Series(dtype="object"),
        "foto": pd.Series(dtype="object"),
    })

def send_dash_out_email(df_dash, desde, hasta):
    """CORREO 1: personas activas con OUT='-' (detalle por día)."""
    if df_dash is None or df_dash.empty:
        return

    total = len(df_dash)
    lines = []
    lines.append(
        f"Se identificaron {total} caso(s) ACTIVOS con '-' en la marcación de SALIDA (PICKING_OUT) "
        f"en el rango procesado {desde.strftime('%d/%m/%Y')} a {hasta.strftime('%d/%m/%Y')} (filtrado por ENTRADA)."
    )
    lines.append("")
    lines.append("Detalle:")
    lines.append("")

    df_dash = df_dash.sort_values(["FECHA_IN", "NOMBRE_DISPLAY", "ID_ORIG"]).copy()
    for _, r in df_dash.iterrows():
        id_orig = str(r.get("ID_ORIG", "")).strip()
        nombre = str(r.get("NOMBRE_DISPLAY", "")).strip()
        fecha_in = r.get("FECHA_IN", None)
        fecha_str = fecha_in.strftime("%d/%m/%Y") if hasattr(fecha_in, "strftime") else str(fecha_in)
        in_dt = r.get("MIN_IN", pd.NaT)
        in_hora = in_dt.strftime("%H:%M:%S") if pd.notna(in_dt) else ""
        lines.append(f"- {fecha_str} | {nombre} | ID: {id_orig} | IN (mín): {in_hora} | OUT: '-'")

    lines.append("")
    lines.append("Nota: Si un (ID, día) tiene '-' en salida dentro del rango, NO se exporta salida para ese día (solo entrada).")

    subject = f"[Marcaciones] Salida con '-' detectada ({desde.strftime('%d/%m')}–{hasta.strftime('%d/%m')})"
    _send_email(subject, "\n".join(lines))

def send_out_alerts_email(df_cross, df_out_madrugada, desde, hasta, hora_tope):
    """CORREO 2 (rango): A) cruza D→D+1, B) salidas madrugada."""
    if (df_cross is None or df_cross.empty) and (df_out_madrugada is None or df_out_madrugada.empty):
        return

    lines = []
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
            in_dt = r.get("MIN_IN_D", pd.NaT)
            out_dt = r.get("MAX_OUT_D1", pd.NaT)
            in_h = in_dt.strftime("%H:%M:%S") if pd.notna(in_dt) else ""
            out_h = out_dt.strftime("%H:%M:%S") if pd.notna(out_dt) else ""
            lines.append(f"- {d_in_s}→{d_out_s} | {nombre} | ID: {id_orig} | IN (mín): {in_h} | OUT (máx): {out_h}")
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
            in_dt = r.get("MIN_IN_RANGE", pd.NaT)
            out_dt = r.get("MAX_OUT_MADRUGADA", pd.NaT)
            in_h = in_dt.strftime("%H:%M:%S") if pd.notna(in_dt) else ""
            out_h = out_dt.strftime("%H:%M:%S") if pd.notna(out_dt) else ""
            lines.append(f"- {d_out_s} | {nombre} | ID: {id_orig} | IN (mín rango): {in_h} | OUT (máx madr): {out_h}")
        lines.append("")
    else:
        lines.append(f"B) SALIDA en madrugada (<= {hora_tope.strftime('%H:%M:%S')}): Sin casos")
        lines.append("")

    subject = f"[Marcaciones] Alertas especiales ({desde.strftime('%d/%m')}–{hasta.strftime('%d/%m')})"
    _send_email(subject, "\n".join(lines))

def send_processed_counts_email(df_export: pd.DataFrame, desde, hasta, raw_path: Path, transformed_path: Path, base_activos_path: Path):
    """
    CORREO 3:
      - Total de marcaciones procesadas
      - Detalle por fecha (según df_export)
      - Adjunta bruto + transformado + BASE_ACTIVOS
    """
    if df_export is None or df_export.empty:
        return

    counts = (
        df_export["fecha"]
        .astype(str)
        .value_counts(dropna=False)
        .to_dict()
    )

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
    lines.append(f"- Bruto: {raw_path.name}")
    lines.append(f"- Transformado: {transformed_path.name}")
    if base_activos_path and base_activos_path.exists():
        lines.append(f"- Activos (RH Nube): {base_activos_path.name}")

    subject = f"[Marcaciones] Total procesado y detalle por fecha ({desde.strftime('%d/%m')}–{hasta.strftime('%d/%m')})"
    attaches = [raw_path, transformed_path]
    if base_activos_path and base_activos_path.exists():
        attaches.append(base_activos_path)
    _send_email(subject, "\n".join(lines), attachments=attaches)

def send_no_data_email_with_attachments(last_processed, min_available, max_available, hoy, raw_path: Path, transformed_path: Path, base_activos_path: Path, input_path=None):
    """
    CORREO: Sin datos (no hay días para procesar)
    - Adjunta AccessControl BRUTO + TRANSFORMADO (plantilla en blanco) + BASE_ACTIVOS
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
    lines.append(f"- Bruto: {raw_path.name}")
    lines.append(f"- Transformado (plantilla en blanco): {transformed_path.name}")
    if base_activos_path and base_activos_path.exists():
        lines.append(f"- Activos (RH Nube): {base_activos_path.name}")
    lines.append("")
    lines.append("Nota: El checkpoint NO fue actualizado, ya que no se procesó ningún día nuevo.")

    subject = f"[Marcaciones] Sin datos ({hoy.strftime('%d/%m/%Y')})"
    attaches = [raw_path, transformed_path]
    if base_activos_path and base_activos_path.exists():
        attaches.append(base_activos_path)
    _send_email(subject, "\n".join(lines), attachments=attaches)


# =========================
# 0) VALIDAR BASE ACTIVOS
# =========================
if not BASE_ACTIVOS.exists():
    raise FileNotFoundError(f"No se encontró el archivo base (activos RH Nube): {BASE_ACTIVOS}")

df_base = pd.read_excel(BASE_ACTIVOS, dtype=str)

col_id_base = find_col(
    ["IDENTIFICADOR_BIOMETRICO", "IDENTIFICADOR BIOMETRICO", "IDENTIFICADOR_BIOMÉTRICO",
     "ID_BIOMETRICO", "ID BIOMETRICO", "BIOMETRICO",
     "DOI", "DNI", "DOCUMENTO"],
    df_base.columns
)
col_ape_base = find_col(["APELLIDOS", "APELLIDO", "apellidos", "apellido"], df_base.columns)
col_nom_base = find_col(["NOMBRES", "NOMBRE", "nombres", "nombre"], df_base.columns)

if not col_id_base:
    raise KeyError("En la base no encontré la columna IDENTIFICADOR_BIOMETRICO (o variantes).")

df_base["ID_ORIG"] = df_base[col_id_base].astype(str).str.strip()
df_base["ID_KEY"]  = df_base[col_id_base].map(id_key)

keep_cols = ["ID_KEY", "ID_ORIG"]
if col_ape_base:
    keep_cols.append(col_ape_base)
if col_nom_base:
    keep_cols.append(col_nom_base)

base_map = (
    df_base[keep_cols]
    .dropna(subset=["ID_KEY"])
    .drop_duplicates(subset=["ID_KEY"], keep="first")
    .copy()
)

if col_ape_base:
    base_map = base_map.rename(columns={col_ape_base: "APELLIDOS"})
else:
    base_map["APELLIDOS"] = np.nan

if col_nom_base:
    base_map = base_map.rename(columns={col_nom_base: "NOMBRES"})
else:
    base_map["NOMBRES"] = np.nan

base_keys = set(base_map["ID_KEY"].astype(str))
if not base_keys:
    raise ValueError("La base de activos quedó sin IDs válidos. Revisa IDENTIFICADOR_BIOMETRICO.")


# =========================
# 1) ENCONTRAR ARCHIVO MÁS RECIENTE ACCESSCONTROL
# =========================
files = sorted(FOLDER.glob(PATTERN), key=lambda p: p.stat().st_mtime, reverse=True)
if not files:
    raise FileNotFoundError(f"No se encontró el archivo {PATTERN} en la carpeta: {FOLDER}")
input_path = files[0]


# =========================
# 1.1) COPIA BRUTA (para adjuntar)
# =========================
ts = datetime.now().strftime("%Y%m%d_%H%M%S")
raw_copy_path = ATTACH_OUT_DIR / f"{input_path.stem}__BRUTO__{ts}{input_path.suffix}"
shutil.copy2(input_path, raw_copy_path)


# =========================
# 2) LEER ACCESSCONTROL
# =========================
df = pd.read_excel(input_path, dtype=str)

col_nombre = next((c for c in df.columns if c.strip().upper() == "NOMBRE"), None)

col_doi = find_col(
    ["DOI", "DNI", "DOCUMENTO", "NRO_DOCUMENTO", "NUMERO_DOCUMENTO", "N° DOCUMENTO",
     "ID", "CODIGO", "CÓDIGO", "IDENTIFICADOR", "IDENTIFICADOR_BIOMETRICO", "IDENTIFICADOR BIOMETRICO"],
    df.columns
)
if not col_doi:
    raise KeyError("No encontré la columna DOI/DNI/DOCUMENTO/ID (ni alternativas) en el Excel AccessControl.")

pick_in = next((c for c in df.columns if c.strip().upper() in ["PICKING_IN", "ENTRADA", "IN"]), None)
pick_out = next((c for c in df.columns if c.strip().upper() in ["PICKING_OUT", "SALIDA", "OUT"]), None)

if not pick_in:
    raise KeyError("No se encontró la columna PICKING_IN (o ENTRADA/IN).")
if not pick_out:
    raise KeyError("No se encontró la columna PICKING_OUT (o SALIDA/OUT).")


# =========================
# 3) CHECKPOINT
# =========================
cp = read_checkpoint()
if cp.get("last_processed_date"):
    last_processed = datetime.strptime(cp["last_processed_date"], "%Y-%m-%d").date()
else:
    last_processed = None


# =========================
# 4) NORMALIZAR + CRUCE POR ID (ACTIVOS)
# =========================
df_work = df.copy()
df_work["ID_ORIG_AC"] = df_work[col_doi].astype(str).str.strip()
df_work["ID_KEY"]     = df_work[col_doi].map(id_key)

df_work = df_work[df_work["ID_KEY"].isin(base_keys)].copy()
if df_work.empty:
    raise ValueError("Tras filtrar por IDs de activos, no quedaron registros en AccessControl.")

df_work["IN_DT"]   = df_work[pick_in].map(parse_fecha)
df_work["OUT_RAW"] = df_work[pick_out]
df_work["OUT_DT"]  = df_work[pick_out].map(parse_fecha)

df_work["IN_DATE"]  = df_work["IN_DT"].dt.date
df_work["OUT_DATE"] = df_work["OUT_DT"].dt.date

available_dates = sorted(d for d in df_work["IN_DATE"].dropna().unique())
if not available_dates:
    raise ValueError("No hay fechas válidas de ENTRADA (IN_DT) en el archivo (tras cruce por activos).")

min_available = available_dates[0]
max_available = available_dates[-1]

hoy = datetime.now().date()

if last_processed is None:
    desde = min_available
else:
    desde = max(last_processed, min_available)

hasta_rango = min(max_available, hoy)

# ✅ SIN DATOS
if desde > hasta_rango:
    print(
        f"✅ No hay días para procesar. Checkpoint={last_processed} | "
        f"max_disponible={max_available} | hoy={hoy}"
    )

    transformed_no_data_path = ATTACH_OUT_DIR / f"{input_path.stem}__TRANSFORMADO__{ts}{input_path.suffix}"
    df_blank = make_blank_export_template()

    # Guardar transformado vacío (adjunto)
    df_blank.to_excel(transformed_no_data_path, index=False)

    # Sobrescribir archivo más reciente con plantilla en blanco
    df_blank.to_excel(input_path, index=False)

    # Correo "SIN DATOS" con 3 adjuntos (bruto + transformado + base activos)
    send_no_data_email_with_attachments(
        last_processed=last_processed,
        min_available=min_available,
        max_available=max_available,
        hoy=hoy,
        raw_path=raw_copy_path,
        transformed_path=transformed_no_data_path,
        base_activos_path=BASE_ACTIVOS,
        input_path=input_path
    )

    # ✅ NO actualizar checkpoint
    raise SystemExit(0)

dates_to_process = [d for d in available_dates if desde <= d <= hasta_rango]
print(f"📌 Checkpoint: {last_processed} | Pendiente desde {desde} hasta {hasta_rango} (días presentes: {len(dates_to_process)})")


# =========================
# 5) FILTRO PRINCIPAL POR ENTRADA EN RANGO
# =========================
df_r = df_work[
    df_work["IN_DT"].notna() &
    (df_work["IN_DATE"] >= desde) &
    (df_work["IN_DATE"] <= hasta_rango)
].copy()

if df_r.empty:
    raise ValueError(
        f"No se encontraron marcaciones con ENTRADA en el rango {desde.strftime('%d/%m/%Y')} a {hasta_rango.strftime('%d/%m/%Y')} (luego del cruce por activos)."
    )

df_r = df_r.merge(base_map[["ID_KEY", "ID_ORIG", "APELLIDOS", "NOMBRES"]], on="ID_KEY", how="left")

if col_nombre:
    df_r["NOMBRE_AC"] = df_r[col_nombre].astype(str)
else:
    df_r["NOMBRE_AC"] = ""

mask_missing_names = df_r["APELLIDOS"].isna() | df_r["NOMBRES"].isna()
if mask_missing_names.any():
    fb = df_r.loc[mask_missing_names, "NOMBRE_AC"].apply(split_nombre)
    df_r.loc[mask_missing_names, "APELLIDOS"] = [a for a, _ in fb]
    df_r.loc[mask_missing_names, "NOMBRES"]   = [b for _, b in fb]

df_r["NOMBRE_DISPLAY"] = (
    df_r["APELLIDOS"].fillna("").astype(str).str.strip() + " " +
    df_r["NOMBRES"].fillna("").astype(str).str.strip()
).str.replace(r"\s+", " ", regex=True).str.strip()

df_r["ID_ORIG"] = df_r["ID_ORIG"].fillna(df_r["ID_ORIG_AC"]).astype(str).str.strip()

df_r["IN_DATE"]  = df_r["IN_DT"].dt.date
df_r["OUT_DATE"] = df_r["OUT_DT"].dt.date


# =========================
# 5.1) Pre-cálculos para reglas de madrugada
# =========================
hora_tope_td = _time_to_td(HORA_TOPE_MADRUGADA)

had_in_by_day = {}
tmp_in = df_r[df_r["IN_DT"].notna()].copy()
if not tmp_in.empty:
    for d in sorted(tmp_in["IN_DATE"].dropna().unique()):
        had_in_by_day[d] = set(tmp_in.loc[tmp_in["IN_DATE"] == d, "ID_KEY"].dropna().astype(str).unique())


# =========================
# 6) CORREOS 1 y 2 (sin adjuntos)
# =========================
df_dash_rows = df_r[df_r["OUT_RAW"].map(is_dash_out)].copy()
if not df_dash_rows.empty:
    dash_min_in = (
        df_dash_rows.groupby(["ID_KEY", "ID_ORIG", "NOMBRE_DISPLAY", "IN_DATE"], dropna=False)["IN_DT"]
        .min()
        .reset_index()
        .rename(columns={"IN_DT": "MIN_IN", "IN_DATE": "FECHA_IN"})
    )
    send_dash_out_email(dash_min_in, desde, hasta_rango)

cross_rows = []
for d in dates_to_process:
    d1 = d + timedelta(days=1)
    tmp = df_r[
        (df_r["IN_DATE"] == d) &
        (df_r["OUT_DT"].notna()) &
        (df_r["OUT_DATE"] == d1) &
        (~df_r["OUT_RAW"].map(is_dash_out))
    ].copy()
    if tmp.empty:
        continue
    agg = (
        tmp.groupby(["ID_KEY", "ID_ORIG", "NOMBRE_DISPLAY"], dropna=False)
        .agg(MIN_IN_D=("IN_DT", "min"), MAX_OUT_D1=("OUT_DT", "max"))
        .reset_index()
    )
    agg["DIA_IN"] = d
    agg["DIA_OUT"] = d1
    cross_rows.append(agg)

df_cross_agg = pd.concat(cross_rows, ignore_index=True) if cross_rows else pd.DataFrame(
    columns=["ID_KEY", "ID_ORIG", "NOMBRE_DISPLAY", "MIN_IN_D", "MAX_OUT_D1", "DIA_IN", "DIA_OUT"]
)

out_madr_rows = []
df_out_all = df_r[(df_r["OUT_DT"].notna()) & (~df_r["OUT_RAW"].map(is_dash_out))].copy()
if not df_out_all.empty:
    out_td = series_time_since_midnight(df_out_all["OUT_DT"])
    df_out_all["_OUT_MADRUGADA"] = out_td <= hora_tope_td

    for d in dates_to_process:
        tmp = df_out_all[(df_out_all["OUT_DATE"] == d) & (df_out_all["_OUT_MADRUGADA"])].copy()
        if tmp.empty:
            continue
        agg = (
            tmp.groupby(["ID_KEY", "ID_ORIG", "NOMBRE_DISPLAY"], dropna=False)
            .agg(MIN_IN_RANGE=("IN_DT", "min"), MAX_OUT_MADRUGADA=("OUT_DT", "max"))
            .reset_index()
        )
        agg["DIA_OUT"] = d
        out_madr_rows.append(agg)

df_out_madrugada_agg = pd.concat(out_madr_rows, ignore_index=True) if out_madr_rows else pd.DataFrame(
    columns=["ID_KEY", "ID_ORIG", "NOMBRE_DISPLAY", "MIN_IN_RANGE", "MAX_OUT_MADRUGADA", "DIA_OUT"]
)

send_out_alerts_email(df_cross_agg, df_out_madrugada_agg, desde, hasta_rango, HORA_TOPE_MADRUGADA)


# ============================================================
# 7) EXPORT (FIX ROBUSTO + AJUSTE SOLICITADO)
# ============================================================
events = []

df_r["_IS_DASH"] = df_r["OUT_RAW"].map(is_dash_out)
dash_day_flag = (
    df_r.groupby(["ID_KEY", "IN_DATE"], dropna=False)["_IS_DASH"]
    .any()
    .reset_index()
    .rename(columns={"_IS_DASH": "HAS_DASH_DAY"})
)

df_in_all = df_r[df_r["IN_DT"].notna()].copy()
if not df_in_all.empty:
    in_td_all = series_time_since_midnight(df_in_all["IN_DT"])
    df_in_all["_IN_MADRUGADA"] = in_td_all <= hora_tope_td
else:
    df_in_all["_IN_MADRUGADA"] = False

def ids_with_late_out_same_day(d: datetime.date) -> set:
    tmp = df_r[
        (df_r["OUT_DT"].notna()) &
        (~df_r["OUT_RAW"].map(is_dash_out)) &
        (df_r["OUT_DATE"] == d)
    ].copy()
    if tmp.empty:
        return set()
    out_td = series_time_since_midnight(tmp["OUT_DT"])
    return set(tmp.loc[out_td > hora_tope_td, "ID_KEY"].dropna().astype(str).unique())

def ids_with_any_out_same_day(d: datetime.date) -> set:
    tmp = df_r[
        (df_r["OUT_DT"].notna()) &
        (~df_r["OUT_RAW"].map(is_dash_out)) &
        (df_r["OUT_DATE"] == d)
    ]
    if tmp.empty:
        return set()
    return set(tmp["ID_KEY"].dropna().astype(str).unique())

for d in dates_to_process:
    d_prev = d - timedelta(days=1)
    d_next = d + timedelta(days=1)

    had_in_prev = had_in_by_day.get(d_prev, set())
    ids_late_out_d = ids_with_late_out_same_day(d)

    df_in_d = df_r[df_r["IN_DATE"] == d].copy()
    valid_in_ids = set()

    if not df_in_d.empty:
        in_td = series_time_since_midnight(df_in_d["IN_DT"])
        df_in_d["_IN_MADRUGADA"] = in_td <= hora_tope_td

        mask_discard = (
            df_in_d["ID_KEY"].astype(str).isin(had_in_prev) &
            df_in_d["_IN_MADRUGADA"] &
            (~df_in_d["ID_KEY"].astype(str).isin(ids_late_out_d))
        )
        df_in_d = df_in_d[~mask_discard].copy()

        if not df_in_d.empty:
            min_in_d = (
                df_in_d.groupby(["ID_KEY"], dropna=False)["IN_DT"]
                .min()
                .reset_index()
                .rename(columns={"IN_DT": "MOVIMIENTO_DT"})
            )
            events.append(min_in_d)
            valid_in_ids = set(min_in_d["ID_KEY"].dropna().astype(str).unique())

    if not valid_in_ids:
        continue

    df_out_cand = df_r[
        (df_r["IN_DATE"] == d) &
        (df_r["OUT_DT"].notna()) &
        (~df_r["OUT_RAW"].map(is_dash_out)) &
        (df_r["ID_KEY"].astype(str).isin(valid_in_ids))
    ].copy()

    if not df_out_cand.empty:
        out_td = series_time_since_midnight(df_out_cand["OUT_DT"])
        mask_out = (df_out_cand["OUT_DATE"] == d) | ((df_out_cand["OUT_DATE"] == d_next) & (out_td <= hora_tope_td))
        df_out_cand = df_out_cand[mask_out].copy()

    df_rescue = df_r[
        (df_r["IN_DATE"] == d_next) &
        (df_r["OUT_DT"].notna()) &
        (~df_r["OUT_RAW"].map(is_dash_out))
    ].copy()

    if not df_rescue.empty:
        df_rescue = df_rescue.merge(
            df_in_all[["ID_KEY", "IN_DT", "_IN_MADRUGADA"]],
            on=["ID_KEY", "IN_DT"],
            how="left"
        )
        df_rescue["_IN_MADRUGADA"] = df_rescue["_IN_MADRUGADA"].fillna(False)

        out_td2 = series_time_since_midnight(df_rescue["OUT_DT"])
        df_rescue["_OUT_MADRUGADA"] = out_td2 <= hora_tope_td

        ids_out_same_day_d = ids_with_any_out_same_day(d)

        df_rescue = df_rescue[
            (df_rescue["_IN_MADRUGADA"]) &
            (df_rescue["ID_KEY"].astype(str).isin(valid_in_ids)) &
            (df_rescue["OUT_DATE"] == d_next) &
            (df_rescue["_OUT_MADRUGADA"]) &
            (~df_rescue["ID_KEY"].astype(str).isin(ids_out_same_day_d))
        ].copy()

        if not df_rescue.empty:
            df_out_cand = pd.concat([df_out_cand, df_rescue], ignore_index=True)

    if df_out_cand.empty:
        continue

    df_out_cand = df_out_cand.merge(dash_day_flag, on=["ID_KEY", "IN_DATE"], how="left")
    df_out_cand["HAS_DASH_DAY"] = df_out_cand["HAS_DASH_DAY"].fillna(False)
    df_out_cand = df_out_cand[~df_out_cand["HAS_DASH_DAY"]].copy()
    if df_out_cand.empty:
        continue

    max_out_d = (
        df_out_cand.groupby(["ID_KEY"], dropna=False)["OUT_DT"]
        .max()
        .reset_index()
        .rename(columns={"OUT_DT": "MOVIMIENTO_DT"})
    )
    events.append(max_out_d)

if not events:
    raise ValueError("No se generaron eventos para exportar (revisa datos).")

df_events = pd.concat(events, ignore_index=True)
df_events = df_events.drop_duplicates(subset=["ID_KEY", "MOVIMIENTO_DT"]).copy()
df_events = df_events.sort_values(["ID_KEY", "MOVIMIENTO_DT"]).reset_index(drop=True)


# =========================
# 8) MERGE CON BASE
# =========================
df_final = df_events.merge(base_map[["ID_KEY", "ID_ORIG", "APELLIDOS", "NOMBRES"]], on="ID_KEY", how="left")


# =========================
# 9) FORMATO FINAL EXPORT
# =========================
df_export = pd.DataFrame({
    "identificador_biometrico": df_final["ID_ORIG"].astype(str).str.strip(),
    "apellidos": df_final["APELLIDOS"].astype(str),
    "nombres": df_final["NOMBRES"].astype(str),
    "fecha": df_final["MOVIMIENTO_DT"].dt.strftime("%d/%m/%Y"),
    "hora": df_final["MOVIMIENTO_DT"].dt.strftime("%H:%M:%S"),
    "serie_dispositivo": np.nan,
    "temperatura": np.nan,
    "foto": np.nan
})


# =========================
# 9.1) FILTRO FINAL
# =========================
fecha_dt = pd.to_datetime(df_export["fecha"], format="%d/%m/%Y", errors="coerce").dt.date
hora_t = pd.to_datetime(df_export["hora"], format="%H:%M:%S", errors="coerce").dt.time
dia_extra = hasta_rango + timedelta(days=1)

mask_keep = (
    fecha_dt.notna() &
    (
        ((fecha_dt >= desde) & (fecha_dt <= hasta_rango)) |
        ((fecha_dt == dia_extra) & (hora_t <= HORA_TOPE_MADRUGADA))
    )
)

dropped = int((~mask_keep).sum())
if dropped > 0:
    print(f"⚠️ Se descartaron {dropped} fila(s) fuera de rango (incluyendo 'día extra' fuera de madrugada).")

df_export = df_export.loc[mask_keep].copy()

if df_export.empty:
    raise ValueError(
        f"Tras aplicar el filtro final, no quedaron filas para exportar. Rango={desde.strftime('%d/%m/%Y')}..{hasta_rango.strftime('%d/%m/%Y')} (+ madrugada hasta {HORA_TOPE_MADRUGADA.strftime('%H:%M:%S')})."
    )


# =========================
# 10) EXPORTACIÓN + CORREO 3
# =========================
transformed_path = ATTACH_OUT_DIR / f"{input_path.stem}__TRANSFORMADO__{ts}{input_path.suffix}"

df_export.to_excel(transformed_path, index=False)
df_export.to_excel(input_path, index=False)

print("✅ Listo, archivo sobreescrito en:", input_path)
print("📎 Transformado guardado en:", transformed_path)
print("📎 Bruto copiado en:", raw_copy_path)

send_processed_counts_email(
    df_export=df_export,
    desde=desde,
    hasta=hasta_rango,
    raw_path=raw_copy_path,
    transformed_path=transformed_path,
    base_activos_path=BASE_ACTIVOS
)


# =========================
# 11) ACTUALIZAR CHECKPOINT (SOLO SI TODO SALIÓ OK)
# =========================
hoy = datetime.now().date()
write_checkpoint(hoy, status="OK")
print(f"🧾 Checkpoint actualizado a: {hoy.strftime('%Y-%m-%d')}")
