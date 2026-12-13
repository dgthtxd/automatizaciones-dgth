import requests
import json
import pandas as pd
import time
import math
import sys
from datetime import datetime

# ──────────────────────────────────────────────────────────────────────────────
# CONFIGURACIÓN
# ──────────────────────────────────────────────────────────────────────────────
EXCEL_PATH = "/home/dgth/odbc/data/personal_activos.xlsx"

BASE_URL  = "https://pucp.kissflow.com/dataset/2/AcUgoqK4pdde/DGTH_DS_Activos_a_la_Fecha_Prueba"
LIST_URL  = f"{BASE_URL}/list"
BATCH_URL = f"{BASE_URL}/batch"

HEADERS = {
    "Accept":              "application/json",
    "Content-Type":        "application/json",
    "X-Access-Key-Id":     "Akcacf1e22-18e0-4b8f-b8de-3594ae2b1efe",
    "X-Access-Key-Secret": "LevOYIojANp1T22mCI3eEuTs9rqgza1EBV7bBu0EY2ReRd1IEHHuu6iACvksM5HTmQyvfnO8urFrPKUN5I2aw",
}

MOSTRAR_REGISTRO_MUESTRA = True
REGISTRO_MUESTRA_NUMERO  = 1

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
    "ft":                              "FT",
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
    "nacionalidad":                    "Nacionalidad",
    "hijos":                           "Numero_de_hijos",
}

# ── COLUMNAS TIPO FECHA EN KISSFLOW ──────────────────────────────────────────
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


# ──────────────────────────────────────────────────────────────────────────────
# GENERAR CORREO PRIVADO
# ──────────────────────────────────────────────────────────────────────────────
def generar_correo_privado(correo):
    """
    Enmascara el correo tomando la primera mitad (ceil) del usuario.
    Ej: kleber.espinoza@pucp.edu.pe -> kleber.e*****@pucp.edu.pe
    """
    if not correo or not isinstance(correo, str):
        return ""
    correo   = correo.strip()
    at_index = correo.find("@")
    if at_index <= 0:
        return ""
    username = correo[:at_index]
    domain   = correo[at_index + 1:]
    half     = math.ceil(len(username) / 2)
    return f"{username[:half]}*****@{domain}"


# ──────────────────────────────────────────────────────────────────────────────
# PASO 1: OBTENER TODOS LOS IDs
# ──────────────────────────────────────────────────────────────────────────────
def get_all_ids(page_size=5000):
    print("\n[PASO 1] Obteniendo IDs existentes en Kissflow...")

    page = 1
    ids  = []

    while True:
        response = requests.get(
            url=LIST_URL,
            headers=HEADERS,
            params={"page_number": page, "page_size": page_size},
            timeout=60,
        )
        response.raise_for_status()
        data = response.json().get("Data", [])
        if not data:
            break
        ids.extend([row["_id"] for row in data if "_id" in row])
        if len(data) < page_size:
            break
        page += 1

    print(f"         Total encontrados: {len(ids)}")
    return ids


# ──────────────────────────────────────────────────────────────────────────────
# PASO 2: ELIMINAR EN BATCH
# ──────────────────────────────────────────────────────────────────────────────
def delete_batch_by_ids(ids, batch_size=500, pause_seconds=0.5):
    print("\n[PASO 2] Eliminando registros existentes...")

    total = len(ids)
    if total == 0:
        print("         Sin registros para eliminar.")
        return True

    batches     = [ids[i:i + batch_size] for i in range(0, total, batch_size)]
    n_batches   = len(batches)
    print_every = max(1, n_batches // 5)   # progreso ~5 veces como maximo

    print(f"         Total: {total} | Batches: {n_batches}")

    t0                = time.time()
    total_confirmados = 0

    for idx, batch_ids in enumerate(batches, start=1):
        payload  = [{"_id": rid, "_is_deleted": True} for rid in batch_ids]
        response = requests.post(url=BATCH_URL, headers=HEADERS, json=payload, timeout=120)

        try:
            response_data = response.json()
        except ValueError:
            response_data = None

        if response.status_code in [200, 201]:
            confirmados        = len(response_data) if isinstance(response_data, list) else len(payload)
            total_confirmados += confirmados
            if idx % print_every == 0 or idx == n_batches:
                print(f"         [{idx:>3}/{n_batches}] Eliminados acumulados: {total_confirmados}")
        else:
            print(f"\n[ERROR]  Fallo en batch eliminacion {idx}/{n_batches} - Status {response.status_code}")
            if isinstance(response_data, dict):
                print(f"         Tipo   : {response_data.get('type')}")
                print(f"         Codigo : {response_data.get('error_code')}")
                print(f"         Mensaje: {response_data.get('en_message')}")
                print(f"         Req ID : {response_data.get('request_id')}")
            else:
                print(f"         Respuesta: {response.text[:500]}")
            return False

        time.sleep(pause_seconds)

    elapsed = time.time() - t0
    print(f"         Resultado: {total_confirmados}/{total} eliminados en {int(elapsed // 60)}m {int(elapsed % 60)}s")
    return True


# ──────────────────────────────────────────────────────────────────────────────
# PASO 3: PREPARAR DATOS DEL EXCEL
# ──────────────────────────────────────────────────────────────────────────────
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

    kissflow_fields  = set(DICCIONARIO.values())
    cols_descartadas = [c for c in df.columns if c not in kissflow_fields]
    if cols_descartadas:
        print(f"         Descartadas    : {cols_descartadas}")
    df = df[[c for c in df.columns if c in kissflow_fields]]

    df = df.fillna("")

    if "Apellidos_y_Nombres" in df.columns and "Posicion" in df.columns:
        df["Nombre_y_posicion_concatenados"] = (
            df["Apellidos_y_Nombres"].astype(str).str.strip()
            + "-"
            + df["Posicion"].astype(str).str.strip()
        )

    # ── Numero_de_hijos ───────────────────────────────────────────────────────
    if "Numero_de_hijos" in df.columns:
        df["Numero_de_hijos"] = df["Numero_de_hijos"].astype(str).str.strip()
        df["Numero_de_hijos"] = df["Numero_de_hijos"].replace(
            ["", "nan", "NaN", "None", "none", "NULL", "null", "<NA>", "NaT", "nat"], "0"
        )
        df["Numero_de_hijos"] = pd.to_numeric(df["Numero_de_hijos"], errors="coerce").fillna(0).astype(int)

    # ── Fechas -> YYYY-MM-DD ──────────────────────────────────────────────────
    for col in COLUMNAS_FECHA:
        if col in df.columns:
            fechas  = pd.to_datetime(df[col].astype(str).str.strip().replace("", pd.NA), errors="coerce")
            df[col] = fechas.dt.strftime("%Y-%m-%d")
            df[col] = df[col].where(fechas.notna(), None)

    # ── correo_privado ────────────────────────────────────────────────────────
    if "Correo_electronico" in df.columns:
        df["correo_privado"] = df["Correo_electronico"].apply(
            lambda x: generar_correo_privado(x)
            if pd.notna(x) and str(x).strip() not in ["", "nan"] else ""
        )
        muestra = df[["Correo_electronico", "correo_privado"]].head(3)
        print(f"         correo_privado generado (muestra):")
        for _, row in muestra.iterrows():
            print(f"           {row['Correo_electronico']:<40} -> {row['correo_privado']}")

    # ── _id secuencial ────────────────────────────────────────────────────────
    df.insert(0, "_id", [str(i) for i in range(1, len(df) + 1)])

    print(f"         Shape final    : {df.shape[0]} filas x {df.shape[1]} columnas")
    return df


# ──────────────────────────────────────────────────────────────────────────────
# LIMPIAR FECHAS VACIAS ANTES DE ENVIAR A KISSFLOW
# ──────────────────────────────────────────────────────────────────────────────
def limpiar_fechas_vacias(records):
    for record in records:
        for col in COLUMNAS_FECHA:
            if col in record:
                valor = record[col]
                if (
                    valor is None
                    or str(valor).strip() == ""
                    or str(valor).strip().lower() in ["nan", "nat", "none"]
                ):
                    record.pop(col)
    return records


# ──────────────────────────────────────────────────────────────────────────────
# MOSTRAR REGISTRO DE MUESTRA
# ──────────────────────────────────────────────────────────────────────────────
def mostrar_registro_muestra(records, numero_registro=1):
    if not records:
        print("         Sin registros para mostrar.")
        return

    index = numero_registro - 1
    if index < 0 or index >= len(records):
        print(f"         Registro #{numero_registro} fuera de rango (total: {len(records)})")
        return

    r = records[index]
    print(f"\n[MUESTRA] Registro #{numero_registro} | _id: {r.get('_id')} | Name: {r.get('Name')} | correo_privado: {r.get('correo_privado')}")
    print(json.dumps(r, ensure_ascii=False, indent=4))


# ──────────────────────────────────────────────────────────────────────────────
# DIAGNOSTICO: UBICAR REGISTRO EXACTO QUE FALLA
# ──────────────────────────────────────────────────────────────────────────────
def diagnosticar_registro_fallido(batch, inicio_batch):
    print("\n[DIAG]   Buscando registro exacto que genera el error...")

    for local_index, record in enumerate(batch):
        posicion_global = inicio_batch + local_index
        response = requests.post(url=BATCH_URL, headers=HEADERS, json=[record], timeout=60)

        try:
            response_data = response.json()
        except ValueError:
            response_data = None

        if response.status_code not in [200, 201]:
            print(f"[ERROR]  Registro fallido encontrado")
            print(f"         Posicion global : {posicion_global}")
            print(f"         Posicion batch  : {local_index + 1}")
            print(f"         _id             : {record.get('_id')}")
            print(f"         Name            : {record.get('Name')}")
            print(f"         Status          : {response.status_code}")

            if isinstance(response_data, dict):
                print(f"         Tipo            : {response_data.get('type')}")
                print(f"         Codigo          : {response_data.get('error_code')}")
                print(f"         Mensaje         : {response_data.get('en_message')}")
                args = response_data.get("args", {})
                if args:
                    print(f"         Campo           : {args.get('field_id')}")
                    print(f"         Valor           : {args.get('date_string') or args.get('value') or ''}")
                print(f"         Req ID          : {response_data.get('request_id')}")
            else:
                print(f"         Respuesta: {response.text[:500]}")

            print("\n         Contenido del registro que falla:")
            print(json.dumps(record, ensure_ascii=False, indent=4))

            return {
                "posicion_global": posicion_global,
                "posicion_batch":  local_index + 1,
                "record":          record,
                "response_data":   response_data,
                "status_code":     response.status_code,
            }

        time.sleep(0.1)

    print("         Sin registro individual fallido. El error puede ocurrir solo con el batch completo.")
    return None


# ──────────────────────────────────────────────────────────────────────────────
# PASO 4: SUBIR REGISTROS EN BATCH
# ──────────────────────────────────────────────────────────────────────────────
def upload_batch(records, batch_size=500):
    print("\n[PASO 4] Subiendo nuevos registros...")

    total       = len(records)
    batches     = [records[i:i + batch_size] for i in range(0, total, batch_size)]
    n_batches   = len(batches)
    print_every = max(1, n_batches // 10)   # progreso ~10 veces como maximo

    print(f"         Total: {total} | Batches: {n_batches}")

    t0                = time.time()
    total_confirmados = 0

    for i, batch in enumerate(batches, start=1):
        response = requests.post(url=BATCH_URL, headers=HEADERS, json=batch, timeout=120)

        try:
            response_data = response.json()
        except ValueError:
            response_data = None

        if response.status_code in [200, 201]:
            confirmados        = len(response_data) if isinstance(response_data, list) else len(batch)
            total_confirmados += confirmados
            if i % print_every == 0 or i == n_batches:
                pct = int(i / n_batches * 100)
                print(f"         [{i:>3}/{n_batches}] {pct:>3}% | Cargados acumulados: {total_confirmados}")
        else:
            inicio_batch = (i - 1) * batch_size + 1
            fin_batch    = inicio_batch + len(batch) - 1

            print(f"\n[ERROR]  Fallo en batch {i}/{n_batches} (registros {inicio_batch}-{fin_batch}) - Status {response.status_code}")
            print(f"         Confirmados antes del error: {total_confirmados}")

            if isinstance(response_data, dict):
                print(f"         Tipo           : {response_data.get('type')}")
                print(f"         Codigo         : {response_data.get('error_code')}")
                print(f"         Mensaje        : {response_data.get('en_message')}")
                args = response_data.get("args", {})
                if args:
                    print(f"         Campo          : {args.get('field_id')}")
                    print(f"         Valor invalido : {args.get('date_string') or args.get('value') or ''}")
                print(f"         Req ID         : {response_data.get('request_id')}")
            elif isinstance(response_data, list):
                confirmados_batch = len(response_data)
                print(f"         Confirmados en batch  : {confirmados_batch}")
                print(f"         Posible registro prob.: {inicio_batch + confirmados_batch}")
            else:
                print(f"         Respuesta: {response.text[:500]}")

            diagnosticar_registro_fallido(batch, inicio_batch)
            return False, total_confirmados

        time.sleep(0.5)

    elapsed = time.time() - t0
    print(f"         Resultado: {total_confirmados}/{total} cargados en {int(elapsed // 60)}m {int(elapsed % 60)}s")
    return True, total_confirmados


# ──────────────────────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print(f"\n{SEP}")
    print("  SINCRONIZACION DE ACTIVOS - KISSFLOW")
    print(f"{SEP}")

    start_time     = time.time()
    proceso_ok     = True
    total_cargados = 0

    try:
        ids       = get_all_ids(page_size=5000)
        ok_delete = delete_batch_by_ids(ids, batch_size=500, pause_seconds=0.5)

        if not ok_delete:
            proceso_ok = False
        else:
            df      = preparar_datos()
            records = df.to_dict(orient="records")
            records = limpiar_fechas_vacias(records)

            if MOSTRAR_REGISTRO_MUESTRA:
                mostrar_registro_muestra(records, REGISTRO_MUESTRA_NUMERO)

            ok_upload, total_cargados = upload_batch(records, batch_size=500)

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