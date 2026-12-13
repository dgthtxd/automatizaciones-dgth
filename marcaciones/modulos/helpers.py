# helpers.py
from __future__ import annotations

import re
import numpy as np
import pandas as pd
from datetime import datetime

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
    return dt_series.dt.floor("s") - dt_series.dt.normalize()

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
