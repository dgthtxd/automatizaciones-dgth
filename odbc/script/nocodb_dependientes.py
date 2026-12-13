import requests
import pandas as pd
import time
import sys

# ──────────────────────────────────────────────────────────────────────────────
# CONFIGURACION  (← ajustar estos 2 valores)
# ──────────────────────────────────────────────────────────────────────────────
EXCEL_PATH  = "/home/dgth/odbc/data/personal_dependientes.xlsx"
BASE_URL    = "https://nocodb.txdpucp.net"
TABLE_ID    = "mfpt14gv5yv6rg8"
RECORDS_URL = f"{BASE_URL}/api/v2/tables/{TABLE_ID}/records"

HEADERS = {
    "Accept":       "application/json",
    "Content-Type": "application/json",
    "xc-token":     "IZuOQNuz6YLfSTVJ4E8A_68b52HFtBWqsGXG_OG4",
}

SEP = "-" * 60

# ── DICCIONARIO DE MAPEO ─────────────────────────────────────────────────────
# Excel y NocoDB ya usan los mismos nombres → mapeo identidad.
# Si en NocoDB algún campo se llama distinto, cambia el valor aquí.
DICCIONARIO = {
    "id_empleado":                 "id_empleado",
    "sexo":                        "sexo",
    "apellidos_y_nombres_del_hijo": "apellidos_y_nombres_del_hijo",
    "fecha_nacimiento":            "fecha_nacimiento",
    "tipo_documento":              "tipo_documento",
    "n_documento":                 "n_documento",
    "edad":                        "edad",     # viene como "36-9" (años-meses) → texto
    "edad2":                       "edad2",    # viene como "36"           → numérico
}

# ── COLUMNAS A FORMATEAR COMO YYYY-MM-DD ─────────────────────────────────────
COLUMNAS_FECHA = ["fecha_nacimiento"]

# ── COLUMNAS A CONVERTIR A NUMERICO ──────────────────────────────────────────
COLUMNAS_NUMERICAS = ["edad2"]


# ──────────────────────────────────────────────────────────────────────────────
# PASO 1: OBTENER TODOS LOS IDs DE NOCODB
# ──────────────────────────────────────────────────────────────────────────────
def get_all_ids(limit=1000):
    print("\n[PASO 1] Obteniendo IDs existentes en NocoDB...")

    offset = 0
    ids    = []

    while True:
        response = requests.get(
            url=RECORDS_URL,
            headers=HEADERS,
            params={"fields": "Id", "limit": limit, "offset": offset},
            timeout=60,
        )
        response.raise_for_status()

        data    = response.json()
        records = data.get("list", [])

        if not records:
            break

        ids.extend([row["Id"] for row in records if "Id" in row])

        page_info = data.get("pageInfo", {})
        if page_info.get("isLastPage", True) or len(records) < limit:
            break

        offset += limit

    print(f"         Total encontrados: {len(ids)}")
    return ids


# ──────────────────────────────────────────────────────────────────────────────
# PASO 2: ELIMINAR EN BATCH
# ──────────────────────────────────────────────────────────────────────────────
def delete_batch_by_ids(ids, batch_size=100, pause_seconds=0.5):
    print("\n[PASO 2] Eliminando registros existentes...")

    total = len(ids)
    if total == 0:
        print("         Sin registros para eliminar.")
        return True

    batches     = [ids[i:i + batch_size] for i in range(0, total, batch_size)]
    n_batches   = len(batches)
    print_every = max(1, n_batches // 5)

    print(f"         Total: {total} | Batches: {n_batches}")

    t0                = time.time()
    total_confirmados = 0

    for idx, batch_ids in enumerate(batches, start=1):
        payload  = [{"Id": record_id} for record_id in batch_ids]
        response = requests.delete(url=RECORDS_URL, headers=HEADERS, json=payload, timeout=120)

        if response.status_code not in [200, 201]:
            print(f"\n[ERROR]  Fallo en batch eliminacion {idx}/{n_batches} - Status {response.status_code}")
            print(f"         Respuesta: {response.text[:300]}")
            return False

        total_confirmados += len(batch_ids)

        if idx % print_every == 0 or idx == n_batches:
            print(f"         [{idx:>3}/{n_batches}] Eliminados acumulados: {total_confirmados}")

        time.sleep(pause_seconds)

    elapsed = time.time() - t0
    print(f"         Resultado: {total_confirmados}/{total} eliminados en {int(elapsed // 60)}m {int(elapsed % 60)}s")
    return True


# ──────────────────────────────────────────────────────────────────────────────
# PASO 3: PREPARAR DATOS DEL EXCEL
# ──────────────────────────────────────────────────────────────────────────────
def formatear_fecha(valor):
    if valor == "" or pd.isna(valor):
        return None
    try:
        return pd.to_datetime(valor).strftime("%Y-%m-%d")
    except Exception:
        return None


def formatear_numero(valor):
    if valor == "" or pd.isna(valor):
        return 0
    try:
        return int(float(valor))
    except Exception:
        return 0


def preparar_datos():
    print("\n[PASO 3] Preparando datos desde Excel...")

    df = pd.read_excel(EXCEL_PATH, dtype=str)
    print(f"         Shape original : {df.shape[0]} filas x {df.shape[1]} columnas")

    df.columns  = [c.strip().lower() for c in df.columns]
    rename_map  = {k: v for k, v in DICCIONARIO.items() if k in df.columns}
    cols_no_map = [c for c in df.columns if c not in rename_map]
    df          = df.rename(columns=rename_map)

    print(f"         Renombradas    : {len(rename_map)}")
    if cols_no_map:
        print(f"         No mapeadas    : {cols_no_map}")

    df = df.fillna("")

    for col in COLUMNAS_FECHA:
        if col in df.columns:
            df[col] = df[col].apply(formatear_fecha)

    for col in COLUMNAS_NUMERICAS:
        if col in df.columns:
            df[col] = df[col].apply(formatear_numero)

    print(f"         Shape final    : {df.shape[0]} filas x {df.shape[1]} columnas")
    return df


# ──────────────────────────────────────────────────────────────────────────────
# PASO 4: SUBIR REGISTROS EN BATCH
# ──────────────────────────────────────────────────────────────────────────────
def upload_batch(records, batch_size=100, pause_seconds=0.5):
    print("\n[PASO 4] Subiendo nuevos registros...")

    total       = len(records)
    batches     = [records[i:i + batch_size] for i in range(0, total, batch_size)]
    n_batches   = len(batches)
    print_every = max(1, n_batches // 10)

    print(f"         Total: {total} | Batches: {n_batches}")

    t0                = time.time()
    total_confirmados = 0

    for i, batch in enumerate(batches, start=1):
        response = requests.post(url=RECORDS_URL, headers=HEADERS, json=batch, timeout=120)

        if response.status_code not in [200, 201]:
            inicio_batch = (i - 1) * batch_size + 1
            fin_batch    = inicio_batch + len(batch) - 1
            print(f"\n[ERROR]  Fallo en batch {i}/{n_batches} (registros {inicio_batch}-{fin_batch}) - Status {response.status_code}")
            print(f"         Confirmados antes del error: {total_confirmados}")
            print(f"         Respuesta: {response.text[:300]}")
            return False, total_confirmados

        total_confirmados += len(batch)

        if i % print_every == 0 or i == n_batches:
            pct = int(i / n_batches * 100)
            print(f"         [{i:>3}/{n_batches}] {pct:>3}% | Cargados acumulados: {total_confirmados}")

        time.sleep(pause_seconds)

    elapsed = time.time() - t0
    print(f"         Resultado: {total_confirmados}/{total} cargados en {int(elapsed // 60)}m {int(elapsed % 60)}s")
    return True, total_confirmados


# ──────────────────────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print(f"\n{SEP}")
    print("  SINCRONIZACION DE DEPENDIENTES - NOCODB")
    print(f"{SEP}")

    start_time     = time.time()
    proceso_ok     = True
    total_cargados = 0

    try:
        ids       = get_all_ids(limit=1000)
        ok_delete = delete_batch_by_ids(ids, batch_size=100, pause_seconds=0.5)

        if not ok_delete:
            proceso_ok = False
        else:
            df      = preparar_datos()
            records = df.astype(object).where(pd.notnull(df), None).to_dict(orient="records")

            ok_upload, total_cargados = upload_batch(records, batch_size=100, pause_seconds=0.5)

            if not ok_upload:
                proceso_ok = False

    except Exception as e:
        proceso_ok = False
        print(f"\n[ERROR]  Excepcion no controlada")
        print(f"         Tipo    : {type(e).__name__}")
        print(f"         Mensaje : {str(e)}")

    elapsed_total = time.time() - start_time
    estado        = "OK" if proceso_ok else "CON ERRORES"

    print(f"\n{SEP}")
    print(f"  RESULTADO FINAL")
    print(f"  Estado             : {estado}")
    print(f"  Registros cargados : {total_cargados}")
    print(f"  Tiempo total       : {int(elapsed_total // 60)}m {int(elapsed_total % 60)}s")
    print(f"{SEP}\n")

    if not proceso_ok:
        sys.exit(1)