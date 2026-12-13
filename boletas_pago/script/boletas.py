import os
import re
from pathlib import Path
from datetime import datetime
from playwright.sync_api import Playwright, sync_playwright
from time import time


# ============================================================
# CONFIGURACIÓN (Variables de entorno)
# ============================================================

USUARIO = os.environ.get("CENTURIA_USUARIO")
CONTRASENA = os.environ.get("CENTURIA_CONTRASENA")

# Datos que vienen del webhook de n8n
IDS_ENV = os.environ.get("CENTURIA_IDS", "")
FECHAS_INICIALES_ENV = os.environ.get("CENTURIA_FECHAS_INICIALES", "")
FECHAS_FINALES_ENV = os.environ.get("CENTURIA_FECHAS_FINALES", "")

CARPETA_BASE = Path(
    os.environ.get("CENTURIA_CARPETA", "/home/dgth/boletas_pago/data")
)

URL_CENTURIA = "https://centuria.pucp.edu.pe/"


# ============================================================
# INGRESAR DATOS POR TERMINAL
# ============================================================

# ============================================================
# OBTENER DATOS DESDE VARIABLES DE ENTORNO
# ============================================================

def ingresar_datos():

    print("\n==========================================")
    print("      DESCARGA DE BOLETAS - CENTURIA")
    print("==========================================\n")

    # --------------------------------------------------------
    # Validar credenciales
    # --------------------------------------------------------

    if not USUARIO or not CONTRASENA:
        raise ValueError(
            "ERROR: Faltan las variables de entorno "
            "CENTURIA_USUARIO o CENTURIA_CONTRASENA."
        )

    # --------------------------------------------------------
    # Convertir a listas
    # --------------------------------------------------------

    ids = [
        x.strip()
        for x in IDS_ENV.split(",")
        if x.strip()
    ]

    fechas_iniciales = [
        x.strip()
        for x in FECHAS_INICIALES_ENV.split(",")
        if x.strip()
    ]

    fechas_finales = [
        x.strip()
        for x in FECHAS_FINALES_ENV.split(",")
        if x.strip()
    ]

    # --------------------------------------------------------
    # Validar cantidades
    # --------------------------------------------------------

    if not (
        len(ids)
        == len(fechas_iniciales)
        == len(fechas_finales)
    ):
        raise ValueError(
            "\nERROR: La cantidad de IDs, "
            "fechas iniciales y fechas finales "
            "debe ser la misma.\n"
        )

    if not ids:
        raise ValueError(
            "ERROR: No se recibieron datos de trabajadores."
        )

    trabajadores = []

    for id_empleado, fecha_inicial, fecha_final in zip(
        ids,
        fechas_iniciales,
        fechas_finales
    ):
        trabajadores.append({
            "id": id_empleado,
            "fecha_inicial": fecha_inicial,
            "fecha_final": fecha_final
        })

    # --------------------------------------------------------
    # Mostrar datos (para logs de n8n)
    # --------------------------------------------------------

    print("\n==========================================")
    print("DATOS A PROCESAR")
    print("==========================================")

    for i, trabajador in enumerate(trabajadores, start=1):
        print(f"\n{i}. ID: {trabajador['id']}")
        print(f"   Desde: {trabajador['fecha_inicial']}")
        print(f"   Hasta: {trabajador['fecha_final']}")

    print("\n==========================================")

    return trabajadores

# ============================================================
# LIMPIAR NOMBRE
# ============================================================

def limpiar_nombre(texto):

    texto = texto.strip()

    texto = re.sub(
        r'[\\/:*?"<>|]',
        "-",
        texto
    )

    texto = re.sub(
        r"\s+",
        " ",
        texto
    )

    return texto


# ============================================================
# CONVERTIR FECHA DE BOLETA (MM/DD/YYYY -> YYYY-M-D)
# ============================================================

def convertir_fecha_boleta(texto):
    """
    Convierte '5/31/2026' (formato americano MM/DD/YYYY)
    a '2026-5-31' (formato YYYY-M-D).
    Si no puede parsear, devuelve el texto limpio original.
    """

    texto = texto.strip()

    # Buscar patrón de fecha: mes/dia/año
    match = re.search(
        r"(\d{1,2})/(\d{1,2})/(\d{2,4})",
        texto
    )

    if not match:
        # Si no hay fecha reconocible, devolver limpio
        return limpiar_nombre(texto)

    mes = int(match.group(1))
    dia = int(match.group(2))
    anio = int(match.group(3))

    # Si el año viene con 2 dígitos, asumir 20xx
    if anio < 100:
        anio += 2000

    # Formato: 2026-5-31 (sin ceros a la izquierda)
    return f"{anio}-{mes}-{dia}"


# ============================================================
# DETECTAR TIPO DE BOLETA (CTS, GRATI, etc.) desde el nombre
# ============================================================

def detectar_tipo(nombre_src):
    """
    Revisa el nombre real del PDF que da el servidor
    (ej: '02009063202605TE_CTS.pdf') y devuelve una
    etiqueta para diferenciar el tipo de boleta.
    """

    if not nombre_src:
        return ""

    up = nombre_src.upper()

    if "CTS" in up:
        return "CTS"

    if "GRATI" in up or "GRAT" in up:
        return "GRATI"

    if "5TA" in up or "QUINTA" in up:
        return "5TA"

    if "UTILI" in up:
        return "UTILIDADES"

    if "LIQUID" in up:
        return "LIQUIDACION"

    # Boleta normal
    return ""


# ============================================================
# OBTENER NOMBRE DE ARCHIVO DESDE CONTENT-DISPOSITION
# ============================================================

def nombre_desde_content_disposition(cd):

    if not cd:
        return None

    match = re.search(
        r'filename\*?=(?:UTF-8\'\')?"?([^";]+)"?',
        cd,
        re.IGNORECASE
    )

    if match:
        return match.group(1).strip()

    return None


# ============================================================
# OBTENER NOMBRE DESDE URL
# ============================================================

def nombre_desde_url(url):

    if not url:
        return None

    # Quitar parámetros y quedarse con la última parte
    base = url.split("?")[0].split("/")[-1]

    if base:
        return base

    return None


# ============================================================
# CONSTRUIR RUTA ÚNICA (evita colisiones)
# ============================================================

def construir_ruta_unica(carpeta, id_empleado, fecha, tipo):
    """
    Construye la ruta del archivo. Si ya existe una con
    el mismo nombre (mismo día + mismo tipo), agrega un
    contador para no sobreescribir.
    """

    if tipo:
        base = f"{id_empleado}_boleta_{fecha}_{tipo}"
    else:
        base = f"{id_empleado}_boleta_{fecha}"

    ruta = carpeta / f"{base}.pdf"

    if not ruta.exists():
        return ruta, False   # ruta, ya_existia

    # Si existe exactamente igual, la consideramos existente
    # (para no re-descargar en re-ejecuciones)
    return ruta, True


# ============================================================
# OBTENER TODAS LAS BOLETAS
# ============================================================

def obtener_boletas(frame):

    enlaces = frame.locator("a")

    cantidad = enlaces.count()

    boletas = []

    for i in range(cantidad):

        enlace = enlaces.nth(i)

        try:

            if not enlace.is_visible():
                continue

            texto = enlace.inner_text().strip()

        except Exception:

            continue

        if not texto:
            continue

        # Detectar enlaces con fechas
        if re.search(
            r"\b\d{1,2}/\d{1,2}/?(?:\d{2,4})?\b",
            texto
        ):

            boletas.append(
                enlace
            )

    return boletas


# ============================================================
# DESCARGAR BOLETA
# ============================================================

def descargar_boleta(
    page,
    enlace,
    id_empleado,
    numero,
    carpeta_persona
):

    texto_boleta = enlace.inner_text().strip()

    print("\n------------------------------------------")
    print(f"Boleta {numero}: {texto_boleta}")
    print("------------------------------------------")

    # --------------------------------------------------------
    # DEBUG: ver qué contiene el enlace
    # --------------------------------------------------------

    try:
        href = enlace.get_attribute("href")
    except Exception:
        href = None

    try:
        onclick = enlace.get_attribute("onclick")
    except Exception:
        onclick = None

    try:
        target = enlace.get_attribute("target")
    except Exception:
        target = None

    print(f"DEBUG href    = {href}")
    print(f"DEBUG onclick = {onclick}")
    print(f"DEBUG target  = {target}")

    # --------------------------------------------------------
    # Fecha base (del texto del enlace)
    # --------------------------------------------------------

    fecha_nombre = convertir_fecha_boleta(texto_boleta)

    context = page.context

    # --------------------------------------------------------
    # Preparamos listeners para detectar QUÉ pasa al hacer clic
    # --------------------------------------------------------

    nueva_pagina = None
    descarga = None
    respuesta_pdf = None

    def on_page(p):
        nonlocal nueva_pagina
        nueva_pagina = p
        print("DETECTADO: se abrió una nueva página/popup")

    def on_download(d):
        nonlocal descarga
        descarga = d
        print("DETECTADO: se disparó una DESCARGA")

    def on_response(r):
        nonlocal respuesta_pdf
        ct = ""
        try:
            ct = r.headers.get("content-type", "")
        except Exception:
            pass
        if "pdf" in ct.lower() or r.url.lower().endswith(".pdf"):
            respuesta_pdf = r
            print(f"DETECTADO: respuesta PDF -> {r.url}")

    context.on("page", on_page)
    page.on("download", on_download)
    page.on("response", on_response)

    try:
        # ----------------------------------------------------
        # Hacer clic
        # ----------------------------------------------------

        enlace.click()

        # Esperar unos segundos para que algo ocurra
        page.wait_for_timeout(6000)

        contenido = None
        nombre_src = None

        # ----------------------------------------------------
        # CASO 1: Descarga directa
        # ----------------------------------------------------

        if descarga:

            nombre_src = descarga.suggested_filename

            try:
                ruta_temp = descarga.path()
                with open(ruta_temp, "rb") as f:
                    contenido = f.read()
            except Exception:
                contenido = None

            print(f"Fuente: DESCARGA -> {nombre_src}")

        # ----------------------------------------------------
        # CASO 2: Respuesta PDF capturada por red
        # ----------------------------------------------------

        elif respuesta_pdf:

            contenido = respuesta_pdf.body()

            # Intentar nombre por Content-Disposition
            cd = ""
            try:
                cd = respuesta_pdf.headers.get(
                    "content-disposition", ""
                )
            except Exception:
                cd = ""

            nombre_src = (
                nombre_desde_content_disposition(cd)
                or nombre_desde_url(respuesta_pdf.url)
            )

            print(f"Fuente: RESPUESTA -> {nombre_src}")

        # ----------------------------------------------------
        # CASO 3: Se abrió popup/pagina nueva
        # ----------------------------------------------------

        elif nueva_pagina:

            nueva_pagina.wait_for_load_state(
                "domcontentloaded",
                timeout=30000
            )
            nueva_pagina.wait_for_timeout(2000)

            pdf_url = nueva_pagina.url
            print(f"URL nueva pagina = {pdf_url}")

            if pdf_url and pdf_url != "about:blank":

                response = page.request.get(
                    pdf_url,
                    timeout=60000
                )
                print(f"HTTP: {response.status}")

                if response.status == 200:

                    contenido = response.body()

                    cd = ""
                    try:
                        cd = response.headers.get(
                            "content-disposition", ""
                        )
                    except Exception:
                        cd = ""

                    nombre_src = (
                        nombre_desde_content_disposition(cd)
                        or nombre_desde_url(pdf_url)
                    )

                    print(f"Fuente: POPUP -> {nombre_src}")

            nueva_pagina.close()
            nueva_pagina = None

        # ----------------------------------------------------
        # Validar que se obtuvo contenido
        # ----------------------------------------------------

        if not contenido:
            print("No se detectó descarga, popup ni respuesta PDF.")
            return "error"

        # ----------------------------------------------------
        # Detectar tipo (CTS, GRATI, etc.) y construir nombre
        # ----------------------------------------------------

        tipo = detectar_tipo(nombre_src)

        if tipo:
            print(f"Tipo detectado: {tipo}")

        ruta_archivo, ya_existia = construir_ruta_unica(
            carpeta_persona,
            id_empleado,
            fecha_nombre,
            tipo
        )

        if ya_existia:
            print(f"YA EXISTE: {ruta_archivo}")
            return "existente"

        # ----------------------------------------------------
        # Guardar
        # ----------------------------------------------------

        with open(ruta_archivo, "wb") as f:
            f.write(contenido)

        # Validar que sea PDF
        if contenido[:4] == b"%PDF":
            print(f"DESCARGADA: {ruta_archivo}")
        else:
            print(f"DESCARGADA (¿no es PDF?): {ruta_archivo}")

        return "descargada"

    except Exception as e:
        print(f"ERROR: {e}")
        return "error"

    finally:
        # Cerrar popup si quedó abierto
        if nueva_pagina:
            try:
                nueva_pagina.close()
            except Exception:
                pass

        # Quitar los listeners para no acumularlos
        try:
            context.remove_listener("page", on_page)
        except Exception:
            pass
        try:
            page.remove_listener("download", on_download)
        except Exception:
            pass
        try:
            page.remove_listener("response", on_response)
        except Exception:
            pass


# ============================================================
# PROCESAR TRABAJADOR
# ============================================================

def procesar_trabajador(
    page,
    trabajador
):

    id_empleado = trabajador["id"]
    fecha_inicial = trabajador["fecha_inicial"]
    fecha_final = trabajador["fecha_final"]

    print("\n")
    print("=" * 60)
    print(
        f"TRABAJADOR: {id_empleado}"
    )
    print(
        f"PERIODO: "
        f"{fecha_inicial} -> {fecha_final}"
    )
    print("=" * 60)

    # --------------------------------------------------------
    # Crear carpeta
    # --------------------------------------------------------

    carpeta_persona = (
        CARPETA_BASE
        / id_empleado
    )

    carpeta_persona.mkdir(
        parents=True,
        exist_ok=True
    )

    # --------------------------------------------------------
    # Frame
    # --------------------------------------------------------

    frame = page.locator(
        'iframe[name="TargetContent"]'
    ).content_frame

    # --------------------------------------------------------
    # ID
    # --------------------------------------------------------

    campo_id = frame.get_by_role(
        "textbox",
        name="ID Empleado:"
    )

    campo_id.fill(
        id_empleado
    )

    # --------------------------------------------------------
    # Buscar empleado
    # --------------------------------------------------------

    frame.get_by_role(
        "button",
        name="Buscar"
    ).click()

    page.wait_for_timeout(
        1500
    )

    # --------------------------------------------------------
    # Fecha inicial
    # --------------------------------------------------------

    frame.get_by_role(
        "textbox",
        name="Fecha Inicial:"
    ).fill(
        fecha_inicial
    )

    # --------------------------------------------------------
    # Fecha final
    # --------------------------------------------------------

    frame.get_by_role(
        "textbox",
        name="Fecha Final:"
    ).fill(
        fecha_final
    )

    # --------------------------------------------------------
    # Buscar
    # --------------------------------------------------------

    frame.get_by_role(
        "button",
        name="Selec c/Criterios Coincidentes"
    ).click()

    page.wait_for_timeout(
        3000
    )

    # --------------------------------------------------------
    # Buscar boletas
    # --------------------------------------------------------

    boletas = obtener_boletas(
        frame
    )

    print(
        f"\nBoletas encontradas: "
        f"{len(boletas)}"
    )

    if not boletas:

        print(
            "No se encontraron boletas."
        )

        return {
            "id": id_empleado,
            "encontradas": 0,
            "descargadas": 0,
            "errores": 0
        }

    # --------------------------------------------------------
    # Descargar
    # --------------------------------------------------------

    descargadas = 0
    errores = 0

    for numero, enlace in enumerate(
        boletas,
        start=1
    ):

        resultado = descargar_boleta(
            page=page,
            enlace=enlace,
            id_empleado=id_empleado,
            numero=numero,
            carpeta_persona=carpeta_persona
        )

        if resultado == "descargada":

            descargadas += 1

        elif resultado == "error":

            errores += 1

    # --------------------------------------------------------
    # Resultado
    # --------------------------------------------------------

    return {
        "id": id_empleado,
        "fecha_inicial": fecha_inicial,
        "fecha_final": fecha_final,
        "encontradas": len(boletas),
        "descargadas": descargadas,
        "errores": errores,
        "carpeta": str(
            carpeta_persona.resolve()
        )
    }


# ============================================================
# LOGIN
# ============================================================

def iniciar_sesion(page):

    print(
        "\nIngresando a Centuria..."
    )

    page.goto(
        URL_CENTURIA,
        wait_until="domcontentloaded"
    )

    page.get_by_text(
        "Elija uno de los sistemas"
    ).click()

    page.get_by_text(
        "Centuria Recursos Humanos",
        exact=True
    ).click()

    page.get_by_role(
        "textbox",
        name="Ingrese su usuario"
    ).fill(
        USUARIO
    )

    page.get_by_role(
        "textbox",
        name="Ingrese su contraseña aquí"
    ).fill(
        CONTRASENA
    )

    page.get_by_role(
        "button",
        name="INGRESAR"
    ).click()

    page.wait_for_timeout(
        2000
    )

    # --------------------------------------------------------
    # Menú
    # --------------------------------------------------------

    page.get_by_text(
        "Menú Principal : Menú Bú"
    ).click()

    page.get_by_role(
        "menuitem",
        name="Nómina Global y Ausencias"
    ).click()

    page.locator(
        "#HC_GPCE_PRC_PAYSLIP"
    ).click()

    page.get_by_role(
        "menuitem",
        name="Revisión Recibos Autoservicio"
    ).click()

    page.wait_for_timeout(
        2000
    )


# ============================================================
# MAIN
# ============================================================

def run(playwright: Playwright):

    # --------------------------------------------------------
    # Datos manuales
    # --------------------------------------------------------

    trabajadores = ingresar_datos()

    if not trabajadores:

        return

    # --------------------------------------------------------
    # Asegurar que la carpeta base exista
    # --------------------------------------------------------

    CARPETA_BASE.mkdir(
        parents=True,
        exist_ok=True
    )

    # --------------------------------------------------------
    # Browser
    # --------------------------------------------------------

    browser = playwright.chromium.launch(
        headless=True,
        args=["--no-sandbox"]
    )

    # --------------------------------------------------------
    # Context con grabación de video
    # --------------------------------------------------------

    context = browser.new_context(
        accept_downloads=True,
        record_video_dir=str(CARPETA_BASE),
        record_video_size={
            "width": 1280,
            "height": 720
        }
    )

    page = context.new_page()

    resultados = []

    try:

        # ----------------------------------------------------
        # Login una sola vez
        # ----------------------------------------------------

        iniciar_sesion(
            page
        )

        # ----------------------------------------------------
        # Procesar cada trabajador
        # ----------------------------------------------------

        for trabajador in trabajadores:

            try:

                resultado = procesar_trabajador(
                    page=page,
                    trabajador=trabajador
                )

                page.locator("iframe[name=\"TargetContent\"]").content_frame.get_by_role("button", name="Volver a Buscar").click()

                resultados.append(
                    resultado
                )

            except Exception as e:

                print(
                    f"\nERROR procesando "
                    f"{trabajador['id']}: {e}"
                )

                resultados.append({
                    "id": trabajador["id"],
                    "fecha_inicial": trabajador[
                        "fecha_inicial"
                    ],
                    "fecha_final": trabajador[
                        "fecha_final"
                    ],
                    "error": str(e)
                })

    finally:

        # ----------------------------------------------------
        # Obtener ruta del video ANTES de cerrar el context
        # ----------------------------------------------------

        ruta_video = None

        try:
            if page.video:
                ruta_video = page.video.path()
        except Exception:
            pass

        # ----------------------------------------------------
        # Cerrar (aquí se guarda el video)
        # ----------------------------------------------------

        context.close()
        browser.close()

        # ----------------------------------------------------
        # Renombrar el video con fecha y hora
        # ----------------------------------------------------

        if ruta_video:

            try:

                origen = Path(ruta_video)

                nombre_nuevo = (
                    f"grabacion_"
                    f"{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                    f".webm"
                )

                destino = CARPETA_BASE / nombre_nuevo

                origen.rename(destino)

                print(
                    f"\nVideo guardado en: {destino}"
                )

            except Exception as e:

                print(
                    f"\nNo se pudo renombrar el video: {e}"
                )
                print(
                    f"Video original en: {ruta_video}"
                )

    # --------------------------------------------------------
    # Resumen
    # --------------------------------------------------------

    print("\n")
    print("=" * 60)
    print("PROCESO FINALIZADO")
    print("=" * 60)

    for resultado in resultados:

        print(
            f"\nID: {resultado['id']}"
        )

        print(
            f"Encontradas: "
            f"{resultado.get('encontradas', 0)}"
        )

        print(
            f"Descargadas: "
            f"{resultado.get('descargadas', 0)}"
        )

        print(
            f"Errores: "
            f"{resultado.get('errores', 0)}"
        )

        if "carpeta" in resultado:

            print(
                f"Carpeta: "
                f"{resultado['carpeta']}"
            )


# ============================================================
# EJECUTAR
# ============================================================

if __name__ == "__main__":

    with sync_playwright() as playwright:

        run(playwright)