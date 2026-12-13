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
EXCEL_PATH = "/home/dgth/SIRA/administrativos/data/fabric_SIRA.xlsx"

BASE_URL  = "https://pucp.kissflow.com/dataset/2/AcUgoqK4pdde/DGTH_DS_Hist_rico_SIRA_Activos_a_la_Fech_1"
LIST_URL  = f"{BASE_URL}/list"
BATCH_URL = f"{BASE_URL}/batch"

HEADERS = {
    "Accept":              "application/json",
    "Content-Type":        "application/json",
    "X-Access-Key-Id":     "Akcb756f95-4bd4-480b-9552-9a2f329184e7",
    "X-Access-Key-Secret": "pQHXr7rXglwH04f8C0FQGabT0viEGeT5Fmw54WO0QZdc6FLxpkdKq5JncmbE37eAgvBtvd1gZEw1I3QmZdh5w",
}

MOSTRAR_REGISTRO_MUESTRA = True
REGISTRO_MUESTRA_NUMERO = 1

COLUMNAS_FECHA = [
    "Fecha",
    "Fecha_nacimiento",
    "Fecha_Nombramiento",
    "Ingreso_PUCP",
    "Ingreso_Procesos",
    "Fecha_Inicio",
    "Fecha_Fin",
    "Fecha_efectiva",
    "Fecha_cese",
    "Fecha_efectiva_baja",
]

COLUMNAS_EXCLUIR = [
    "situacion",
    "Estado",
]

SEP = "-" * 60


def generar_correo_privado(correo):
    if not correo or not isinstance(correo, str):
        return None

    correo = correo.strip()

    at_index = correo.find("@")

    if at_index <= 0:
        return None

    username = correo[:at_index]
    domain = correo[at_index + 1:]

    mitad = math.ceil(len(username) / 2)

    return f"{username[:mitad]}*****@{domain}"


def get_all_ids(page_size=5000):
    print("\n[PASO 1] Obteniendo IDs existentes en Kissflow...")

    page = 1
    ids = []

    while True:
        response = requests.get(
            LIST_URL,
            headers=HEADERS,
            params={
                "page_number": page,
                "page_size": page_size,
            },
            timeout=60,
        )

        response.raise_for_status()

        data = response.json().get("Data", [])

        if not data:
            break

        ids.extend(
            row["_id"]
            for row in data
            if "_id" in row
        )

        if len(data) < page_size:
            break

        page += 1

    print(f"         Total encontrados: {len(ids)}")

    return ids


def delete_batch_by_ids(ids, batch_size=500, pause_seconds=0.5):
    print("\n[PASO 2] Eliminando registros existentes...")

    total = len(ids)

    if total == 0:
        print("         Sin registros para eliminar.")
        return True

    total_confirmados = 0

    for inicio in range(0, total, batch_size):
        batch_ids = ids[inicio:inicio + batch_size]

        payload = [
            {
                "_id": rid,
                "_is_deleted": True
            }
            for rid in batch_ids
        ]

        response = requests.post(
            BATCH_URL,
            headers=HEADERS,
            json=payload,
            timeout=120,
        )

        if response.status_code not in [200, 201]:
            print(
                f"\n[ERROR] Eliminando registros "
                f"{inicio + 1}-{inicio + len(batch_ids)}"
            )

            try:
                print(
                    json.dumps(
                        response.json(),
                        ensure_ascii=False,
                        indent=4
                    )
                )
            except ValueError:
                print(response.text[:1000])

            return False

        total_confirmados += len(batch_ids)

        print(
            f"         Eliminados: "
            f"{total_confirmados}/{total}"
        )

        time.sleep(pause_seconds)

    return True


def preparar_datos():
    print("\n[PASO 3] Preparando Excel...")

    df = pd.read_excel(
        EXCEL_PATH,
        dtype=str
    )

    df.columns = [
        str(col).strip()
        for col in df.columns
    ]

    print(
        f"         Excel: "
        f"{df.shape[0]} filas x "
        f"{df.shape[1]} columnas"
    )

    columnas_eliminadas = [
        columna
        for columna in COLUMNAS_EXCLUIR
        if columna in df.columns
    ]

    if columnas_eliminadas:
        df = df.drop(
            columns=columnas_eliminadas
        )

        print(
            f"         Columnas excluidas: "
            f"{columnas_eliminadas}"
        )

    df = df.replace({
        "nan": None,
        "NaN": None,
        "None": None,
        "none": None,
        "NULL": None,
        "null": None,
        "<NA>": None,
        "NaT": None,
        "nat": None,
        "": None,
    })

    if "Numero_de_hijos" in df.columns:
        df["Numero_de_hijos"] = pd.to_numeric(
            df["Numero_de_hijos"],
            errors="coerce"
        ).fillna(0).astype(int)

    # ──────────────────────────────────────────────────────────────
    # Conversión del campo FT: F -> Fija, T -> Temporal
    # Caso vacío o distinto, se deja igual.
    # ──────────────────────────────────────────────────────────────
    if "FT" in df.columns:

        def convertir_ft(valor):
            if valor is None:
                return valor

            valor_limpio = str(valor).strip()

            if valor_limpio == "":
                return valor

            mapa = {
                "F": "Fija",
                "T": "Temporal",
            }

            # Usa el valor mapeado; si no coincide, deja el original
            return mapa.get(
                valor_limpio.upper(),
                valor
            )

        df["FT"] = df["FT"].apply(convertir_ft)

    for columna in COLUMNAS_FECHA:
        if columna not in df.columns:
            continue

        fechas = pd.to_datetime(
            df[columna],
            errors="coerce"
        )

        df[columna] = fechas.dt.strftime(
            "%Y-%m-%d"
        )

        df[columna] = df[columna].where(
            fechas.notna(),
            None
        )

    if "Correo_electronico" in df.columns:
        df["correo_privado"] = df[
            "Correo_electronico"
        ].apply(generar_correo_privado)

    # ──────────────────────────────────────────────────────────────
    # Concatenación Nombre/Posición según la fecha máxima del campo Fecha
    # - Fecha == max_fecha  -> Apellidos_y_Nombres-Posicion
    # - Fecha != max_fecha  -> (Vacante)-Posicion
    # ──────────────────────────────────────────────────────────────
    if "Apellidos_y_Nombres" in df.columns and "Posicion" in df.columns:

        nombres = (
            df["Apellidos_y_Nombres"]
            .fillna("")
            .astype(str)
            .str.strip()
        )

        posicion = (
            df["Posicion"]
            .fillna("")
            .astype(str)
            .str.strip()
        )

        if "Fecha" in df.columns:
            # Reparseamos porque 'Fecha' ya fue convertida a string "%Y-%m-%d"
            fechas = pd.to_datetime(
                df["Fecha"],
                errors="coerce"
            )

            max_fecha = fechas.max()

            print(
                f"         Fecha máxima detectada: {max_fecha}"
            )

            # Máscara: True si la fila tiene la fecha máxima
            es_fecha_max = fechas == max_fecha

            # Por defecto todos son (Vacante)-Posicion
            df["Nombre_y_posicion_concatenados"] = (
                "(Vacante)-" + posicion
            )

            # Los de fecha máxima se concatenan de forma normal
            df.loc[es_fecha_max, "Nombre_y_posicion_concatenados"] = (
                nombres[es_fecha_max] + "-" + posicion[es_fecha_max]
            )

        else:
            # Si no existe la columna Fecha, comportamiento original
            df["Nombre_y_posicion_concatenados"] = (
                nombres + "-" + posicion
            )

    if "_id" in df.columns:
        df = df.drop(
            columns=["_id"]
        )

    df.insert(
        0,
        "_id",
        [
            str(i)
            for i in range(1, len(df) + 1)
        ]
    )

    print(
        f"         Preparado: "
        f"{df.shape[0]} registros x "
        f"{df.shape[1]} columnas"
    )

    return df


def limpiar_registros(records):
    registros_limpios = []

    valores_nulos = {
        "",
        "nan",
        "nat",
        "none",
        "null",
        "<na>",
    }

    for record in records:
        limpio = {}

        for campo, valor in record.items():

            if pd.isna(valor):
                valor = None

            if isinstance(valor, str):
                valor = valor.strip()

                if valor.lower() in valores_nulos:
                    valor = None

            if (
                campo in COLUMNAS_FECHA
                and valor is None
            ):
                continue

            limpio[campo] = valor

        registros_limpios.append(limpio)

    return registros_limpios


def mostrar_registro_muestra(
    records,
    numero_registro=1
):
    if not records:
        print("         Sin registros para mostrar.")
        return

    index = numero_registro - 1

    if index < 0 or index >= len(records):
        print(
            f"         Registro #{numero_registro} "
            f"fuera de rango."
        )
        return

    record = records[index]

    print(
        f"\n[MUESTRA] Registro #{numero_registro}"
    )

    print(
        json.dumps(
            record,
            ensure_ascii=False,
            indent=4,
            default=str
        )
    )


def diagnosticar_registro_fallido(
    batch,
    inicio_global
):
    print(
        "\n[DIAG] Buscando registro que genera error..."
    )

    for index, record in enumerate(batch):

        response = requests.post(
            BATCH_URL,
            headers=HEADERS,
            json=[record],
            timeout=60,
        )

        if response.status_code not in [
            200,
            201
        ]:
            posicion = inicio_global + index

            print(
                f"\n[ERROR] Registro #{posicion}"
            )

            print(
                f"_id: {record.get('_id')}"
            )

            print(
                f"Name: {record.get('Name')}"
            )

            try:
                error = response.json()

                print(
                    json.dumps(
                        error,
                        ensure_ascii=False,
                        indent=4
                    )
                )

            except ValueError:
                print(response.text[:1000])

            print("\nRegistro enviado:")

            print(
                json.dumps(
                    record,
                    ensure_ascii=False,
                    indent=4,
                    default=str
                )
            )

            return False

        time.sleep(0.1)

    print(
        "         No se encontró un registro "
        "individual con error."
    )

    return True


def upload_batch(
    records,
    batch_size=500,
    pause_seconds=0.5
):
    print("\n[PASO 4] Subiendo registros...")

    total = len(records)
    total_confirmados = 0

    if total == 0:
        print("         Sin registros para cargar.")
        return True, 0

    for inicio in range(
        0,
        total,
        batch_size
    ):
        batch = records[
            inicio:inicio + batch_size
        ]

        response = requests.post(
            BATCH_URL,
            headers=HEADERS,
            json=batch,
            timeout=120,
        )

        if response.status_code not in [
            200,
            201
        ]:
            print(
                f"\n[ERROR] Batch "
                f"{inicio + 1}-"
                f"{inicio + len(batch)}"
            )

            try:
                error = response.json()

                print(
                    json.dumps(
                        error,
                        ensure_ascii=False,
                        indent=4
                    )
                )

            except ValueError:
                print(response.text[:1000])

            diagnosticar_registro_fallido(
                batch,
                inicio + 1
            )

            return False, total_confirmados

        total_confirmados += len(batch)

        porcentaje = round(
            total_confirmados / total * 100,
            2
        )

        print(
            f"         "
            f"{total_confirmados}/{total} "
            f"({porcentaje}%)"
        )

        time.sleep(pause_seconds)

    return True, total_confirmados


if __name__ == "__main__":

    print(f"\n{SEP}")
    print("SINCRONIZACION DE ACTIVOS - KISSFLOW")
    print(SEP)

    inicio = time.time()

    proceso_ok = True
    total_cargados = 0

    try:
        ids = get_all_ids(
            page_size=5000
        )

        ok_delete = delete_batch_by_ids(
            ids,
            batch_size=500,
            pause_seconds=0.5
        )

        if not ok_delete:
            proceso_ok = False

        else:
            df = preparar_datos()

            records = df.to_dict(
                orient="records"
            )

            records = limpiar_registros(
                records
            )

            if MOSTRAR_REGISTRO_MUESTRA:
                mostrar_registro_muestra(
                    records,
                    REGISTRO_MUESTRA_NUMERO
                )

            ok_upload, total_cargados = upload_batch(
                records,
                batch_size=500,
                pause_seconds=0.5
            )

            if not ok_upload:
                proceso_ok = False

    except Exception as e:
        proceso_ok = False

        print(
            f"\n[ERROR] "
            f"{type(e).__name__}: {e}"
        )

    tiempo = time.time() - inicio

    print(f"\n{SEP}")

    print(
        "Estado: "
        + (
            "OK"
            if proceso_ok
            else "CON ERRORES"
        )
    )

    print(
        f"Registros cargados: "
        f"{total_cargados}"
    )

    print(
        f"Tiempo: "
        f"{int(tiempo // 60)}m "
        f"{int(tiempo % 60)}s"
    )

    print(SEP)

    if not proceso_ok:
        sys.exit(1)