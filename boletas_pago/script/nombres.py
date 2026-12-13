import os
import re
from playwright.sync_api import Playwright, sync_playwright


# ============================================================
# CONFIGURACIÓN (Variables de entorno)
# ============================================================

USUARIO = os.environ.get("CENTURIA_USUARIO")
CONTRASENA = os.environ.get("CENTURIA_CONTRASENA")

# IDs que vienen del webhook de n8n
# Ejemplo: "20201269,20201504"
IDS_ENV = os.environ.get("CENTURIA_IDS", "")

URL_CENTURIA = "https://centuria.pucp.edu.pe/"


# ============================================================
# LOGIN Y NAVEGACIÓN AL MÓDULO
# ============================================================

def iniciar_sesion(page):

    print("\nIngresando a Centuria...")

    page.goto(
        URL_CENTURIA,
        wait_until="domcontentloaded"
    )

    # --------------------------------------------------------
    # Selección de sistema
    # --------------------------------------------------------

    page.locator("div").filter(
        has_text=re.compile(
            r"^CENTURIA Elija uno de los sistemas CENTURIA$"
        )
    ).locator("div").nth(1).click()

    page.get_by_role("listitem").filter(
        has_text="Centuria Recursos Humanos"
    ).click()

    # --------------------------------------------------------
    # Credenciales
    # --------------------------------------------------------

    page.get_by_role(
        "textbox",
        name="Ingrese su usuario"
    ).fill(USUARIO)

    page.get_by_role(
        "textbox",
        name="Ingrese su contraseña aquí"
    ).fill(CONTRASENA)

    page.get_by_role(
        "button",
        name="INGRESAR"
    ).click()

    page.wait_for_timeout(2000)

    # --------------------------------------------------------
    # Navegar al módulo de Datos Personales
    # --------------------------------------------------------

    page.get_by_role(
        "menuitem",
        name="Menú Principal"
    ).click()

    page.locator("#HC_WORKFORCE_ADMINISTRATION").click()
    page.locator("#CO_PERSONAL_INFORMATION").click()
    page.locator("#HC_PERSON_BIO").click()

    page.locator(
        "#crefli_HC_PERSONAL_DATA2"
    ).get_by_role(
        "menuitem",
        name="Modificación Datos Personales"
    ).click()

    page.wait_for_timeout(2000)


# ============================================================
# OBTENER NOMBRE DE UNA PERSONA
# ============================================================

def obtener_nombre(page, id_empleado):

    frame = page.locator(
        'iframe[name="TargetContent"]'
    ).content_frame

    # --------------------------------------------------------
    # Escribir el ID
    # --------------------------------------------------------

    campo_id = frame.get_by_role(
        "textbox",
        name="ID Empleado:"
    )

    campo_id.click()
    campo_id.fill(id_empleado)

    # --------------------------------------------------------
    # Buscar
    # --------------------------------------------------------

    frame.get_by_role(
        "button",
        name="Buscar"
    ).click()

    page.wait_for_timeout(2500)

    # --------------------------------------------------------
    # Leer el nombre
    # --------------------------------------------------------

    nombre_locator = frame.locator(
        '[id="NAMES_NAME_DISPLAY$0"]'
    )

    # Esperar a que aparezca
    nombre_locator.wait_for(
        state="visible",
        timeout=15000
    )

    nombre = nombre_locator.inner_text().strip()

    return nombre


# ============================================================
# VOLVER A BUSCAR (para el siguiente ID)
# ============================================================

def volver_a_buscar(page):

    try:

        page.get_by_role(
            "menuitem",
            name="Modificación Datos Personales"
        ).click()

        page.wait_for_timeout(2000)

    except Exception as e:

        print(f"  Aviso al volver a buscar: {e}")


# ============================================================
# MAIN
# ============================================================

def run(playwright: Playwright) -> None:

    print("\n==========================================")
    print("   SCRAPING DE NOMBRES - CENTURIA")
    print("==========================================\n")

    # --------------------------------------------------------
    # Validar credenciales
    # --------------------------------------------------------

    if not USUARIO or not CONTRASENA:
        raise ValueError(
            "ERROR: Faltan CENTURIA_USUARIO "
            "o CENTURIA_CONTRASENA."
        )

    # --------------------------------------------------------
    # Obtener IDs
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

    print(f"IDs a procesar: {ids}\n")

    # --------------------------------------------------------
    # Browser
    # --------------------------------------------------------

    browser = playwright.chromium.launch(
        headless=True,
        args=["--no-sandbox"]
    )

    context = browser.new_context()
    page = context.new_page()

    resultados = []

    try:

        # ----------------------------------------------------
        # Login una sola vez
        # ----------------------------------------------------

        iniciar_sesion(page)

        # ----------------------------------------------------
        # Procesar cada ID
        # ----------------------------------------------------

        for i, id_empleado in enumerate(ids):

            print(f"\n----------------------------------------")
            print(f"Procesando ID: {id_empleado}")
            print(f"----------------------------------------")

            try:

                nombre = obtener_nombre(page, id_empleado)

                print(f"  NOMBRE: {nombre}")

                resultados.append({
                    "id": id_empleado,
                    "nombre": nombre
                })

            except Exception as e:

                print(f"  ERROR: {e}")

                resultados.append({
                    "id": id_empleado,
                    "nombre": None,
                    "error": str(e)
                })

            # Volver a buscar para el siguiente
            # (excepto en el último)
            if i < len(ids) - 1:
                volver_a_buscar(page)

    finally:

        context.close()
        browser.close()

    # --------------------------------------------------------
    # Resumen final (para logs de n8n)
    # --------------------------------------------------------

    print("\n")
    print("=" * 60)
    print("RESULTADOS")
    print("=" * 60)

    for r in resultados:

        print(f"\nID: {r['id']}")

        if r.get("nombre"):
            print(f"Nombre: {r['nombre']}")
        else:
            print(f"Nombre: (no encontrado)")
            if "error" in r:
                print(f"Error: {r['error']}")

    print("\n" + "=" * 60)

    # --------------------------------------------------------
    # Salida JSON (útil si n8n parsea el stdout)
    # --------------------------------------------------------

    import json

    print("\nJSON_RESULTADO:")
    print(json.dumps(resultados, ensure_ascii=False))


# ============================================================
# EJECUTAR
# ============================================================

if __name__ == "__main__":

    with sync_playwright() as playwright:

        run(playwright)