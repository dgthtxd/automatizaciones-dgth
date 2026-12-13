import requests
import json
import pandas as pd
import time
import math
import sys
from datetime import datetime

# ──────────────────────────────────────────────────────────────────────────────
# CONFIGURACION
# ──────────────────────────────────────────────────────────────────────────────
EXCEL_PATH  = "/home/dgth/odbc/data/personal_activos.xlsx"
BASE_URL    = "https://nocodb.txdpucp.net"
TABLE_ID    = "mvwqt5ow2we93c9"
RECORDS_URL = f"{BASE_URL}/api/v2/tables/{TABLE_ID}/records"

HEADERS = {
    "Accept":       "application/json",
    "Content-Type": "application/json",
    "xc-token":     "IZuOQNuz6YLfSTVJ4E8A_68b52HFtBWqsGXG_OG4",
}

SEP = "-" * 60

# ── DICCIONARIO DE MAPEO ──────────────────────────────────────────────────────
DICCIONARIO = {
    "id_reg":                          "Name",
    "fecha":                           "Fecha",
    "id_empleado":                     "Id_PUCP",
    "apellidos_y_nombres":             "Apellidos_y_Nombres",
    "apellido_1":                      "Primer_Apellido",
    "apellido_2":                      "Segundo_Apellido",
    "nombre_1":                        "Primer_Nombre",
    "nombre_2":                        "Segundo_Nombre",
    "sexo":                            "Sexo",
    "estado_civil":                    "Estado_civil",
    "fecha_nacimiento":                "Fecha_nacimiento",
    "edad":                            "Edad",
    "prefijo":                         "Prefijo",
    "unidad_de_negocio":               "Unidad_de_negocio",
    "descripcion_unidad_de_negocio":   "Labor",
    "reg_empleado":                    "Reg_Empl",
    "grupo_pago":                      "Grupo_pago",
    "id_puesto":                       "id_puesto",
    "descripcion_puesto":              "Puesto",
    "descripcion_corta_puesto":        "descr_corta_puesto",
    "posicion":                        "Id_Posicion",
    "descripcion_posicion":            "Posicion",
    "f/t":                             "FT",
    "dedicacion":                      "Dedicacion",
    "horas_semanales":                 "Horas_sem",
    "vinculo":                         "Vinculo",
    "fecha_nombramiento":              "Fecha_Nombramiento",
    "fecha_ingreso_pucp":              "Ingreso_PUCP",
    "fecha_ingreso_proc":              "Ingreso_Procesos",
    "ts":                              "TS",
    "funcion_puesto":                  "funcion_puesto",
    "descripcion_funcion_puesto":      "Categoria",
    "familia_puesto":                  "familia_puesto",
    "descripcion_familia":             "Familia_Puesto_1",
    "descripcion_corta_familia":       "descr_corta_familia",
    "unidad_organiz":                  "Unidad_ORG",
    "unidad_general":                  "Unidad_general",
    "sub_unidad":                      "Sub_unidad",
    "seccion":                         "Seccion",
    "tipo_sede":                       "Tipo_unidad",
    "familia_corto":                   "familia_corto",
    "descripcion_unidad_organizativa": "descr_unidad_organizativa",
    "descripcion_corta_unidad":        "descr_corta_unidad",
    "descripcion_larga_unidad":        "descr_larga_unidad",
    "unidad_padre":                    "unidad_padre",
    "posicion_jefe":                   "Id_Posicion_jefe",
    "descripcion_posicion_jefe":       "Posicion_jefe",
    "apellidos_y_nombres_jefe":        "Apellidos_y_Nombres_del_jefe",
    "indicador":                       "Indicador",
    "cpj":                             "CPJ",
    "ajd":                             "AJD",
    "controlable":                     "Controlable",
    "apt_seg_vida_accid":              "apt_seg_vida_accid",
    "personal_del_pool":               "correo_privado",
    "sindicato":                       "Sindicato",
    "n_contrato":                      "Id_Contrato",
    "fecha_inicio":                    "Fecha_Inicio",
    "fecha_fin":                       "Fecha_Fin",
    "ts_fecha_fin":                    "TS_Fecha_Fin",
    "plantilla":                       "Plantilla",
    "tipo_contrato":                   "Tipo_Contrato",
    "telefono_1":                      "Telefono_1",
    "telefono_2":                      "Telefono_2",
    "correo_electronico":              "Correo_electronico",
    "unidad":                          "Unidad",
    "actividad":                       "Actividad",
    "ref_presupuestal":                "Referencia",
    "linea_de_accion":                 "Linea",
    "sede":                            "Sede",
    "tipo_documento":                  "Tipo_documento",
    "n_documento":                     "Documento",
    "fecha_efectiva":                  "Fecha_efectiva",
    "accion":                          "Accion",
    "correo_privado":                  "correo_privado",
    "nacionalidad":                    "Nacionalidad",
    "hijos":                           "Numero_de_hijos",
}

# ── COLUMNAS A FORMATEAR COMO YYYY-MM-DD ─────────────────────────────────────
COLUMNAS_FECHA = [
    "Fecha",
    "Fecha_nacimiento",
    "Fecha_Nombramiento",
    "Ingreso_PUCP",
    "Ingreso_Procesos",
    "Fecha_Inicio",
    "Fecha_Fin",
    "Fecha_efectiva",
]

# ── COLUMNAS A CONVERTIR A NUMERICO ──────────────────────────────────────────
COLUMNAS_NUMERICAS = ["Numero_de_hijos"]


# ──────────────────────────────────────────────────────────────────────────────
# CALCULAR CORREO PRIVADO
# ──────────────────────────────────────────────────────────────────────────────
def calcular_correo_privado(correo: str) -> str:
    """
    Enmascara el correo tomando la primera mitad (ceil) del usuario.
    Ej: kleber.espinoza@pucp.edu.pe -> kleber.e*****@pucp.edu.pe
    """
    if not isinstance(correo, str):
        return ""
    correo = correo.strip()
    if not correo or "@" not in correo:
        return ""
    at_pos      = correo.find("@")
    if at_pos <= 0:
        return ""
    local_part  = correo[:at_pos]
    domain_part = correo[at_pos + 1:]
    half_len    = math.ceil(len(local_part) / 2)
    return local_part[:half_len] + "*****@" + domain_part


# ──────────────────────────────────────────────────────────────────────────────
# CALCULAR ANIOS DECIMALES: (fecha_fin - fecha_inicio) / 365
# ──────────────────────────────────────────────────────────────────────────────
def calcular_anios_decimal(fecha_inicio, fecha_fin):
    """
    Calcula la diferencia entre dos fechas en anios decimales: dias / 365.
    Ej: fecha_inicio=2000-11-20, fecha_fin=hoy con 9205 dias -> 25.22
    """
    if fecha_inicio is None or fecha_fin is None:
        return None
    if isinstance(fecha_inicio, str) and fecha_inicio.strip() == "":
        return None
    if isinstance(fecha_fin, str) and fecha_fin.strip() == "":
        return None
    try:
        d1 = pd.to_datetime(fecha_inicio)
        d2 = pd.to_datetime(fecha_fin)

        dias = (d2 - d1).days

        return round(dias / 365, 2)
    except Exception:
        return None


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
    """Convierte cualquier formato de fecha a YYYY-MM-DD. Retorna None si no es valido."""
    if valor == "" or pd.isna(valor):
        return None
    try:
        return pd.to_datetime(valor).strftime("%Y-%m-%d")
    except Exception:
        return None


def formatear_numero(valor):
    """Convierte a entero. Retorna 0 si no es valido."""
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

    if "Correo_electronico" in df.columns:
        df["correo_privado"] = df["Correo_electronico"].apply(calcular_correo_privado)
        muestra = df[["Correo_electronico", "correo_privado"]].head(3)
        print(f"         correo_privado generado (muestra):")
        for _, row in muestra.iterrows():
            print(f"           {row['Correo_electronico']:<40} -> {row['correo_privado']}")
    else:
        print("[ERROR]  Columna 'Correo_electronico' no encontrada. correo_privado queda vacio.")
        df["correo_privado"] = ""

    for col in COLUMNAS_FECHA:
        if col in df.columns:
            df[col] = df[col].apply(formatear_fecha)

    for col in COLUMNAS_NUMERICAS:
        if col in df.columns:
            df[col] = df[col].apply(formatear_numero)

    hoy = datetime.now()

    if "Fecha_nacimiento" in df.columns:
        df["Edad"] = df["Fecha_nacimiento"].apply(lambda x: calcular_anios_decimal(x, hoy))
        print("         Edad recalculada como (hoy - Fecha_nacimiento)/365")

    if "Ingreso_Procesos" in df.columns:
        df["TS"] = df["Ingreso_Procesos"].apply(lambda x: calcular_anios_decimal(x, hoy))
        print("         TS recalculada como (hoy - Ingreso_Procesos)/365")

    if "Ingreso_Procesos" in df.columns and "Fecha_Fin" in df.columns:
        df["TS_Fecha_Fin"] = df.apply(
            lambda row: calcular_anios_decimal(row["Ingreso_Procesos"], row["Fecha_Fin"]), axis=1
        )
        print("         TS_Fecha_Fin recalculada como (Fecha_Fin - Ingreso_Procesos)/365")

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
    print("  SINCRONIZACION DE ACTIVOS - NOCODB")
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