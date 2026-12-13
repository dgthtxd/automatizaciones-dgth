# pipeline.py
from __future__ import annotations

import shutil
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

from config import (
    FOLDER, PATTERN, BASE_ACTIVOS, ATTACH_OUT_DIR, HORA_TOPE_MADRUGADA,
)
from checkpoint import read_checkpoint, write_checkpoint
from helpers import (
    find_col, id_key, parse_fecha, split_nombre, is_dash_out,
    make_blank_export_template, _time_to_td, series_time_since_midnight
)
from mailer import (
    send_out_alerts_email,
    send_processed_counts_email, send_no_data_email_with_attachments,
    send_raw_file_to_boss
)
from export_logic import build_events


def prepare_base_data():
    """Prepara y valida la base de activos."""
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

    return base_map, base_keys


def load_accesscontrol():
    """Carga el archivo AccessControl más reciente."""
    files = sorted(FOLDER.glob(PATTERN), key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        raise FileNotFoundError(f"No se encontró el archivo {PATTERN} en la carpeta: {FOLDER}")
    
    input_path = files[0]
    
    # Copia bruta para adjuntar
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    raw_copy_path = ATTACH_OUT_DIR / f"{input_path.stem}__BRUTO__{ts}{input_path.suffix}"
    shutil.copy2(input_path, raw_copy_path)
    
    return input_path, raw_copy_path, ts


def normalize_accesscontrol(df, base_keys):
    """Normaliza el AccessControl y filtra por activos."""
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

    # Capturar columnas de sede y puesto (entrada y salida) si existen
    sede_in_col  = find_col(["SEDE_ENTRADA", "SEDE ENTRADA", "SEDE_IN", "SEDE IN"],  df.columns)
    puesto_in_col  = find_col(["PUESTO_ENTRADA", "PUESTO ENTRADA", "PUESTO_IN", "PUESTO IN"],  df.columns)
    sede_out_col = find_col(["SEDE_SALIDA", "SEDE SALIDA", "SEDE_OUT", "SEDE OUT"],  df.columns)
    puesto_out_col = find_col(["PUESTO_SALIDA", "PUESTO SALIDA", "PUESTO_OUT", "PUESTO OUT"], df.columns)

    df_work["SEDE_ENTRADA"]  = df_work[sede_in_col].astype(str).str.strip()  if sede_in_col  else ""
    df_work["PUESTO_ENTRADA"] = df_work[puesto_in_col].astype(str).str.strip() if puesto_in_col else ""
    df_work["SEDE_SALIDA"]   = df_work[sede_out_col].astype(str).str.strip()  if sede_out_col  else ""
    df_work["PUESTO_SALIDA"]  = df_work[puesto_out_col].astype(str).str.strip() if puesto_out_col else ""

    return df_work, col_nombre


def enrich_with_names(df_work, base_map, col_nombre):
    """Enriquece el dataframe con nombres de la base."""
    df_work = df_work.merge(base_map[["ID_KEY", "ID_ORIG", "APELLIDOS", "NOMBRES"]], on="ID_KEY", how="left")

    if col_nombre:
        df_work["NOMBRE_AC"] = df_work[col_nombre].astype(str)
    else:
        df_work["NOMBRE_AC"] = ""

    mask_missing_names = df_work["APELLIDOS"].isna() | df_work["NOMBRES"].isna()
    if mask_missing_names.any():
        fb = df_work.loc[mask_missing_names, "NOMBRE_AC"].apply(split_nombre)
        df_work.loc[mask_missing_names, "APELLIDOS"] = [a for a, _ in fb]
        df_work.loc[mask_missing_names, "NOMBRES"]   = [b for _, b in fb]

    df_work["NOMBRE_DISPLAY"] = (
        df_work["APELLIDOS"].fillna("").astype(str).str.strip() + " " +
        df_work["NOMBRES"].fillna("").astype(str).str.strip()
    ).str.replace(r"\s+", " ", regex=True).str.strip()

    df_work["ID_ORIG"] = df_work["ID_ORIG"].fillna(df_work["ID_ORIG_AC"]).astype(str).str.strip()

    return df_work


def process_for_centuria(df_work, base_map, last_processed):
    """
    Procesa marcaciones desde checkpoint+1 hasta la última fecha disponible.
    Retorna el DataFrame listo para Centuria.
    """
    print("\n" + "="*60)
    print("📊 PROCESAMIENTO PARA CENTURIA (según checkpoint)")
    print("="*60)
    
    available_dates = sorted(d for d in df_work["IN_DATE"].dropna().unique())
    if not available_dates:
        raise ValueError("No hay fechas válidas de ENTRADA en AccessControl.")
    
    min_available = available_dates[0]
    max_available = available_dates[-1]
    
    # Determinar fecha inicial según checkpoint
    if last_processed is None:
        desde = min_available
    else:
        desde = max(last_processed + timedelta(days=1), min_available)
    
    # Procesar hasta la última fecha disponible
    hasta = max_available
    
    print(f"📌 Checkpoint: {last_processed}")
    print(f"📅 Rango Centuria: {desde.strftime('%d/%m/%Y')} a {hasta.strftime('%d/%m/%Y')}")
    
    # Verificar si hay datos nuevos
    if desde > hasta:
        print("⚠️ No hay datos nuevos para Centuria (checkpoint ya está actualizado)")
        return None, desde, hasta
    
    dates_to_process = [d for d in available_dates if desde <= d <= hasta]
    print(f"📋 Días a procesar: {len(dates_to_process)}")
    
    # Filtrar datos para Centuria
    df_centuria = df_work[
        df_work["IN_DT"].notna() &
        (df_work["IN_DATE"] >= desde) &
        (df_work["IN_DATE"] <= hasta)
    ].copy()
    
    if df_centuria.empty:
        print("⚠️ No hay datos para Centuria")
        return None, desde, hasta
    
    # Construir eventos
    df_events = build_events(df_r=df_centuria, dates_to_process=dates_to_process, hora_tope_time=HORA_TOPE_MADRUGADA)
    df_final = df_events.merge(base_map[["ID_KEY", "ID_ORIG", "APELLIDOS", "NOMBRES"]], on="ID_KEY", how="left")
    
    print(f"✅ {len(df_final)} marcaciones generadas para Centuria")
    
    return df_final, desde, hasta


def process_for_rh_nube(df_work, base_map, last_processed, raw_copy_path, transformed_path, ts):
    """
    Procesa solo las fechas nuevas desde el checkpoint.
    Retorna el DataFrame para RH Nube y envía correos.
    """
    print("\n" + "="*60)
    print("📊 PROCESAMIENTO PARA RH NUBE (según checkpoint)")
    print("="*60)
    
    available_dates = sorted(d for d in df_work["IN_DATE"].dropna().unique())
    min_available = available_dates[0]
    max_available = available_dates[-1]
    hoy = datetime.now().date()
    
    if last_processed is None:
        desde = min_available
    else:
        desde = max(last_processed + timedelta(days=1), min_available)
    
    # ✅ CORRECCIÓN: Procesar hasta la última fecha disponible en el archivo
    # No limitamos a "hoy" porque el archivo puede tener datos históricos completos
    hasta_rango = max_available
    
    print(f"📌 Checkpoint: {last_processed}")
    print(f"📅 Rango RH Nube: {desde.strftime('%d/%m/%Y')} a {hasta_rango.strftime('%d/%m/%Y')}")
    
    # ✅ SIN DATOS
    if desde > hasta_rango:
        print(f"✅ No hay días nuevos para procesar para RH Nube")
        
        df_blank = make_blank_export_template()
        df_blank.to_excel(transformed_path, index=False)
        
        send_no_data_email_with_attachments(
            last_processed=last_processed,
            min_available=min_available,
            max_available=max_available,
            hoy=hoy,
            raw_path=raw_copy_path,
            transformed_path=transformed_path,
            base_activos_path=BASE_ACTIVOS,
            input_path=None
        )
        
        return None, desde, hasta_rango
    
    dates_to_process = [d for d in available_dates if desde <= d <= hasta_rango]
    print(f"📋 Días nuevos a procesar: {len(dates_to_process)}")
    
    # Filtrar datos para RH Nube
    df_r = df_work[
        df_work["IN_DT"].notna() &
        (df_work["IN_DATE"] >= desde) &
        (df_work["IN_DATE"] <= hasta_rango)
    ].copy()
    
    if df_r.empty:
        raise ValueError(
            f"No se encontraron marcaciones con ENTRADA en el rango {desde.strftime('%d/%m/%Y')} a {hasta_rango.strftime('%d/%m/%Y')}."
        )
    
    # Enviar correos de alertas
    send_alert_emails(df_r, dates_to_process, desde, hasta_rango)
    
    # Construir eventos
    df_events = build_events(df_r=df_r, dates_to_process=dates_to_process, hora_tope_time=HORA_TOPE_MADRUGADA)
    df_final = df_events.merge(base_map[["ID_KEY", "ID_ORIG", "APELLIDOS", "NOMBRES"]], on="ID_KEY", how="left")
    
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
    
    # Filtro final (incluye día extra solo madrugada)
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
        print(f"⚠️ Se descartaron {dropped} fila(s) fuera de rango para RH Nube")
    
    df_export = df_export.loc[mask_keep].copy()
    
    if df_export.empty:
        raise ValueError(
            f"Tras aplicar el filtro final, no quedaron filas para exportar a RH Nube."
        )
    
    print(f"✅ {len(df_export)} marcaciones generadas para RH Nube")
    
    # Exportar
    df_export.to_excel(transformed_path, index=False)
    
    # Enviar correo general (a todos) con transformado + activos
    send_processed_counts_email(
        df_export=df_export,
        desde=desde,
        hasta=hasta_rango,
        raw_path=raw_copy_path,
        transformed_path=transformed_path,
        base_activos_path=BASE_ACTIVOS
    )
    
    # Enviar correo adicional SOLO al jefe con archivo bruto
    send_raw_file_to_boss(
        df_export=df_export,
        desde=desde,
        hasta=hasta_rango,
        raw_path=raw_copy_path
    )
    
    return df_export, desde, hasta_rango


def send_alert_emails(df_r, dates_to_process, desde, hasta_rango):
    """Envía el correo combinado de alertas especiales (A, B y C)."""
    hora_tope_td = _time_to_td(HORA_TOPE_MADRUGADA)
    
    # Preparar datos para C) Salida con '-'
    df_dash_rows = df_r[df_r["OUT_RAW"].map(is_dash_out)].copy()
    df_dash_agg = None
    if not df_dash_rows.empty:
        _dash_base = (
            df_dash_rows.groupby(["ID_KEY", "ID_ORIG", "NOMBRE_DISPLAY", "IN_DATE"], dropna=False)
            .agg(MIN_IN=("IN_DT", "min"),
                 SEDE_ENTRADA=("SEDE_ENTRADA", "first"),
                 PUESTO_ENTRADA=("PUESTO_ENTRADA", "first"))
            .reset_index()
            .rename(columns={"IN_DATE": "FECHA_IN"})
        )
        df_dash_agg = _dash_base
    
    # Preparar datos para A) ENTRADA día D y SALIDA día D+1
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
            .agg(MIN_IN_D=("IN_DT", "min"), MAX_OUT_D1=("OUT_DT", "max"),
                 SEDE_ENTRADA=("SEDE_ENTRADA", "first"),
                 PUESTO_ENTRADA=("PUESTO_ENTRADA", "first"),
                 SEDE_SALIDA=("SEDE_SALIDA", "first"),
                 PUESTO_SALIDA=("PUESTO_SALIDA", "first"))
            .reset_index()
        )
        agg["DIA_IN"] = d
        agg["DIA_OUT"] = d1
        cross_rows.append(agg)
    
    df_cross_agg = pd.concat(cross_rows, ignore_index=True) if cross_rows else pd.DataFrame(
        columns=["ID_KEY", "ID_ORIG", "NOMBRE_DISPLAY", "MIN_IN_D", "MAX_OUT_D1",
                 "DIA_IN", "DIA_OUT", "SEDE_ENTRADA", "PUESTO_ENTRADA", "SEDE_SALIDA", "PUESTO_SALIDA"]
    )
    
    # Preparar datos para B) SALIDA en madrugada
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
                .agg(MIN_IN_RANGE=("IN_DT", "min"), MAX_OUT_MADRUGADA=("OUT_DT", "max"),
                     SEDE_ENTRADA=("SEDE_ENTRADA", "first"),
                     PUESTO_ENTRADA=("PUESTO_ENTRADA", "first"),
                     SEDE_SALIDA=("SEDE_SALIDA", "first"),
                     PUESTO_SALIDA=("PUESTO_SALIDA", "first"))
                .reset_index()
            )
            agg["DIA_OUT"] = d
            out_madr_rows.append(agg)
    
    df_out_madrugada_agg = pd.concat(out_madr_rows, ignore_index=True) if out_madr_rows else pd.DataFrame(
        columns=["ID_KEY", "ID_ORIG", "NOMBRE_DISPLAY", "MIN_IN_RANGE", "MAX_OUT_MADRUGADA",
                 "DIA_OUT", "SEDE_ENTRADA", "PUESTO_ENTRADA", "SEDE_SALIDA", "PUESTO_SALIDA"]
    )
    
    # Enviar correo combinado con A, B y C
    send_out_alerts_email(df_cross_agg, df_out_madrugada_agg, df_dash_agg, desde, hasta_rango, HORA_TOPE_MADRUGADA)


def run():
    """Pipeline principal con doble procesamiento."""
    print("="*60)
    print("🚀 INICIANDO PIPELINE DE MARCACIONES")
    print("="*60)
    
    # 1. Preparar base de datos
    base_map, base_keys = prepare_base_data()
    
    # 2. Cargar AccessControl
    input_path, raw_copy_path, ts = load_accesscontrol()
    print(f"\n📁 Archivo: {input_path.name}")
    
    df = pd.read_excel(input_path, dtype=str)
    
    # 3. Normalizar AccessControl
    df_work, col_nombre = normalize_accesscontrol(df, base_keys)
    df_work = enrich_with_names(df_work, base_map, col_nombre)
    
    # 4. Leer checkpoint (necesario para ambos procesamientos)
    cp = read_checkpoint()
    if cp.get("last_processed_date"):
        last_processed = datetime.strptime(cp["last_processed_date"], "%Y-%m-%d").date()
    else:
        last_processed = None
    
    print(f"\n📌 Checkpoint actual: {last_processed.strftime('%Y-%m-%d') if last_processed else 'None'}")
    
    # 5. PRIMER PROCESAMIENTO: Para Centuria (desde checkpoint+1 → última fecha)
    df_centuria, desde_centuria, hasta_centuria = process_for_centuria(df_work, base_map, last_processed)
    
    # 6. Generar archivo Centuria
    if df_centuria is not None and not df_centuria.empty:
        print("\n📊 Generando archivo Centuria...")
        try:
            from centuria_builder import generate_centuria_file
            generate_centuria_file(df_centuria, desde_centuria, hasta_centuria)
            print("✅ Archivo Centuria generado exitosamente")
        except Exception as e:
            print(f"⚠️ Error al generar archivo Centuria: {e}")
    else:
        print("⚠️ No se generó archivo Centuria (sin datos)")
    
    # 7. SEGUNDO PROCESAMIENTO: Para RH Nube (desde checkpoint+1 → última fecha)
    transformed_path = ATTACH_OUT_DIR / f"{input_path.stem}__TRANSFORMADO__{ts}{input_path.suffix}"
    
    df_rh_nube, desde_rh, hasta_rh = process_for_rh_nube(
        df_work, base_map, last_processed, raw_copy_path, transformed_path, ts
    )
    
    # 8. Actualizar checkpoint solo si procesamos datos nuevos para RH Nube
    if df_rh_nube is not None and not df_rh_nube.empty:
        write_checkpoint(hasta_rh, status="OK")
        print(f"\n🧾 Checkpoint actualizado a: {hasta_rh.strftime('%Y-%m-%d')}")
        
        # Sobrescribir el archivo original con los datos de RH Nube
        df_rh_nube.to_excel(input_path, index=False)
        print(f"✅ Archivo original actualizado: {input_path}")
    
    print("\n" + "="*60)
    print("✅ PIPELINE COMPLETADO")
    print("="*60)


if __name__ == "__main__":
    run()
