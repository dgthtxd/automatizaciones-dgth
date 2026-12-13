import os
import re
import json
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload


# ============================================================
# CONFIGURACIÓN (Variables de entorno)
# ============================================================

# Credenciales OAuth
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")
GOOGLE_REFRESH_TOKEN = os.environ.get("GOOGLE_REFRESH_TOKEN", "")

# ID de la carpeta de Drive donde se subirá todo
GOOGLE_CARPETA_DRIVE = os.environ.get("GOOGLE_CARPETA_DRIVE", "")

# Carpeta local base donde el script de boletas guarda todo
CARPETA_BASE = Path(
    os.environ.get("CENTURIA_CARPETA", "/home/dgth/boletas_pago/data")
)

# IDs que vienen del webhook de n8n
IDS_ENV = os.environ.get("CENTURIA_IDS", "")

# JSON con los nombres, viene del nodo "Code in JavaScript"
# Ejemplo: '[{"id":"H0003664","nombre":"MIGUEL APOLO"},...]'
NOMBRES_ENV = os.environ.get("CENTURIA_NOMBRES", "")

SCOPES = ["https://www.googleapis.com/auth/drive"]


# ============================================================
# CARGAR MAPA DE NOMBRES (id -> nombre)
# ============================================================

def cargar_nombres():

    mapa = {}

    if not NOMBRES_ENV:
        print(
            "AVISO: No se recibió CENTURIA_NOMBRES. "
            "Las carpetas usarán solo el ID."
        )
        return mapa

    try:
        datos = json.loads(NOMBRES_ENV)

        for persona in datos:
            id_emp = str(persona.get("id", "")).strip()
            nombre = str(persona.get("nombre", "")).strip()

            if id_emp:
                mapa[id_emp] = nombre

    except Exception as e:
        print(f"AVISO: Error al parsear CENTURIA_NOMBRES: {e}")

    return mapa


# ============================================================
# LIMPIAR NOMBRE DE CARPETA
# ============================================================

def limpiar_nombre(texto):

    texto = texto.strip()

    # Quitar caracteres problemáticos para nombres
    texto = re.sub(r'[\\/:*?"<>|]', "-", texto)

    # Colapsar espacios múltiples
    texto = re.sub(r"\s+", " ", texto)

    return texto


# ============================================================
# CONECTAR A DRIVE (OAuth con refresh token)
# ============================================================

def conectar_drive():

    if (
        not GOOGLE_CLIENT_ID
        or not GOOGLE_CLIENT_SECRET
        or not GOOGLE_REFRESH_TOKEN
    ):
        raise ValueError(
            "ERROR: Faltan variables OAuth "
            "(GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET "
            "o GOOGLE_REFRESH_TOKEN)."
        )

    credenciales = Credentials(
        token=None,
        refresh_token=GOOGLE_REFRESH_TOKEN,
        client_id=GOOGLE_CLIENT_ID,
        client_secret=GOOGLE_CLIENT_SECRET,
        token_uri="https://oauth2.googleapis.com/token",
        scopes=SCOPES
    )

    servicio = build(
        "drive",
        "v3",
        credentials=credenciales
    )

    return servicio


# ============================================================
# HACER PÚBLICA UNA CARPETA (cualquiera con el link puede ver)
# ============================================================

def hacer_publica(servicio, id_carpeta):

    try:

        permiso = {
            "type": "anyone",
            "role": "reader"
        }

        servicio.permissions().create(
            fileId=id_carpeta,
            body=permiso,
            fields="id"
        ).execute()

        print("  Permiso público aplicado (cualquiera con el link).")

    except Exception as e:

        print(f"  AVISO: No se pudo hacer pública la carpeta: {e}")


# ============================================================
# BUSCAR CARPETA EN DRIVE (para no duplicar)
# Devuelve (id, webViewLink) o (None, None)
# ============================================================

def buscar_carpeta(servicio, nombre, id_padre):

    # Escapar comillas simples en el nombre para el query
    nombre_query = nombre.replace("'", "\\'")

    query = (
        f"name = '{nombre_query}' "
        f"and mimeType = 'application/vnd.google-apps.folder' "
        f"and '{id_padre}' in parents "
        f"and trashed = false"
    )

    resultado = servicio.files().list(
        q=query,
        spaces="drive",
        fields="files(id, name, webViewLink)"
    ).execute()

    archivos = resultado.get("files", [])

    if archivos:
        return archivos[0]["id"], archivos[0].get("webViewLink")

    return None, None


# ============================================================
# CREAR CARPETA EN DRIVE
# Devuelve (id, webViewLink)
# ============================================================

def crear_carpeta(servicio, nombre, id_padre):

    existente_id, existente_link = buscar_carpeta(
        servicio,
        nombre,
        id_padre
    )

    if existente_id:
        print(f"  Carpeta ya existe en Drive: {nombre}")
        return existente_id, existente_link

    metadata = {
        "name": nombre,
        "mimeType": "application/vnd.google-apps.folder",
        "parents": [id_padre]
    }

    carpeta = servicio.files().create(
        body=metadata,
        fields="id, webViewLink"
    ).execute()

    print(f"  Carpeta creada en Drive: {nombre}")

    return carpeta.get("id"), carpeta.get("webViewLink")


# ============================================================
# SUBIR UN ARCHIVO
# ============================================================

def subir_archivo(servicio, ruta_archivo, id_carpeta_drive):

    nombre = ruta_archivo.name

    nombre_query = nombre.replace("'", "\\'")

    # Evitar duplicados
    query = (
        f"name = '{nombre_query}' "
        f"and '{id_carpeta_drive}' in parents "
        f"and trashed = false"
    )

    resultado = servicio.files().list(
        q=query,
        spaces="drive",
        fields="files(id, name)"
    ).execute()

    if resultado.get("files", []):
        print(f"    YA EXISTE: {nombre}")
        return

    metadata = {
        "name": nombre,
        "parents": [id_carpeta_drive]
    }

    media = MediaFileUpload(
        str(ruta_archivo),
        resumable=True
    )

    servicio.files().create(
        body=metadata,
        media_body=media,
        fields="id"
    ).execute()

    print(f"    SUBIDO: {nombre}")


# ============================================================
# SUBIR UNA CARPETA COMPLETA (recursivo)
# Devuelve (id_carpeta, webViewLink)
# ============================================================

def subir_carpeta(
    servicio,
    ruta_local,
    id_padre_drive,
    nombre_drive=None,
    es_raiz=False
):

    ruta_local = Path(ruta_local)

    # Si no se pasa un nombre personalizado, usar el de la carpeta local
    if nombre_drive is None:
        nombre_drive = ruta_local.name

    id_carpeta, link_carpeta = crear_carpeta(
        servicio,
        nombre_drive,
        id_padre_drive
    )

    # Hacer pública SOLO la carpeta raíz de la persona
    # (las subcarpetas heredan el permiso del padre)
    if es_raiz:
        hacer_publica(servicio, id_carpeta)

    for elemento in ruta_local.iterdir():

        if elemento.is_file():
            subir_archivo(servicio, elemento, id_carpeta)

        elif elemento.is_dir():
            # Subcarpetas mantienen su nombre original
            subir_carpeta(servicio, elemento, id_carpeta)

    return id_carpeta, link_carpeta


# ============================================================
# EJECUTAR
# ============================================================

if __name__ == "__main__":

    print("\n==========================================")
    print("   SUBIENDO A GOOGLE DRIVE")
    print("==========================================\n")

    # --------------------------------------------------------
    # Validar configuración
    # --------------------------------------------------------

    if not GOOGLE_CARPETA_DRIVE:
        raise ValueError(
            "ERROR: Falta la variable de entorno "
            "GOOGLE_CARPETA_DRIVE (ID de la carpeta de Drive)."
        )

    # --------------------------------------------------------
    # Obtener lista de IDs
    # --------------------------------------------------------

    ids = [
        x.strip()
        for x in IDS_ENV.split(",")
        if x.strip()
    ]

    if not ids:
        raise ValueError(
            "ERROR: No se recibieron IDs "
            "(variable CENTURIA_IDS vacía)."
        )

    print(f"IDs a subir: {ids}\n")

    # --------------------------------------------------------
    # Cargar nombres (id -> nombre)
    # --------------------------------------------------------

    mapa_nombres = cargar_nombres()

    # --------------------------------------------------------
    # Fecha y hora actual en Lima, Perú (UTC-5)
    # Formato: 2026-05-15-T143001
    # --------------------------------------------------------

    zona_lima = ZoneInfo("America/Lima")

    fecha_envio = datetime.now(zona_lima).strftime(
        "%Y-%m-%d-T%H%M%S"
    )

    print(f"Fecha de envío (Lima): {fecha_envio}\n")

    # --------------------------------------------------------
    # Conectar
    # --------------------------------------------------------

    servicio = conectar_drive()

    # --------------------------------------------------------
    # Lista para guardar los resultados con sus links
    # --------------------------------------------------------

    resultados = []

    # --------------------------------------------------------
    # Subir SOLO las carpetas de los IDs indicados
    # --------------------------------------------------------

    for id_empleado in ids:

        carpeta_local = CARPETA_BASE / id_empleado

        print(f"\n----------------------------------------")
        print(f"Procesando: {id_empleado}")
        print(f"----------------------------------------")

        nombre_persona = mapa_nombres.get(id_empleado, "")

        if not carpeta_local.exists():
            print(f"  NO EXISTE localmente: {carpeta_local}")
            resultados.append({
                "id": id_empleado,
                "nombre": nombre_persona,
                "fecha": fecha_envio,
                "link": None,
                "estado": "no_existe_local"
            })
            continue

        if not carpeta_local.is_dir():
            print(f"  No es una carpeta: {carpeta_local}")
            resultados.append({
                "id": id_empleado,
                "nombre": nombre_persona,
                "fecha": fecha_envio,
                "link": None,
                "estado": "no_es_carpeta"
            })
            continue

        # ----------------------------------------------------
        # Construir el nombre de la carpeta en Drive
        # Formato: CÓDIGO - NOMBRES Y APELLIDOS - FECHA
        # ----------------------------------------------------

        if nombre_persona:
            nombre_drive = (
                f"{id_empleado} - "
                f"{nombre_persona} - "
                f"{fecha_envio}"
            )
        else:
            # Si no hay nombre, usar solo código y fecha
            nombre_drive = (
                f"{id_empleado} - "
                f"{fecha_envio}"
            )

        nombre_drive = limpiar_nombre(nombre_drive)

        print(f"  Nombre en Drive: {nombre_drive}")

        id_carpeta, link_carpeta = subir_carpeta(
            servicio,
            carpeta_local,
            GOOGLE_CARPETA_DRIVE,
            nombre_drive=nombre_drive,
            es_raiz=True
        )

        print(f"  LINK DE DRIVE: {link_carpeta}")

        resultados.append({
            "id": id_empleado,
            "nombre": nombre_persona,
            "fecha": fecha_envio,
            "link": link_carpeta,
            "estado": "subida"
        })

    # --------------------------------------------------------
    # Resumen legible (para revisar en logs)
    # --------------------------------------------------------

    print("\n")
    print("=" * 60)
    print("RESUMEN DE ENLACES")
    print("=" * 60)

    for r in resultados:

        print(f"\nCódigo: {r['id']}")
        print(f"Nombre: {r['nombre'] or '(sin nombre)'}")
        print(f"Fecha:  {r['fecha']}")

        if r["link"]:
            print(f"Link de Drive: {r['link']}")
        else:
            print(f"Link de Drive: (no se subió - {r['estado']})")

    print("\n" + "=" * 60)

    # --------------------------------------------------------
    # Salida JSON (para que n8n la parsee)
    # --------------------------------------------------------

    print("\nJSON_RESULTADO:")
    print(json.dumps(resultados, ensure_ascii=False))

    print("\n==========================================")
    print("   PROCESO FINALIZADO")
    print("==========================================\n")