import sys
import json
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from config import URL_LOGIN, URL_CUENTA_BANCARIA, USUARIO, PASSWORD
from helpers import limpiar, parsear_fecha_efectiva
from browser import crear_driver, switch_target, escribir_campo_id, click_boton_id, guardar_cambios
from recorder import Recorder
from actions import (
    seleccionar_tipo_cuenta,
    resolver_codigo_banco,
    click_lupa_banco,
    escribir_banco_en_ptmodframe_0,
    click_consultar_banco,
    seleccionar_resultado_banco,
    escribir_numero_cuenta,
    escribir_nombre_cuenta,
    ir_especific_elecciones_pago_neto,
    escribir_tipo_proceso_nomina,
    escribir_fecha_efectiva_pago_neto,
    seleccionar_metodo_pago_transferencia,
    escribir_account_id_pago_neto,
    escribir_porcentaje_pago_neto,
    activar_checkbox_default_pago_neto,
)


# ── Parseo de argumentos ──────────────────────────────────────────────────────

def parsear_args():
    try:
        data = json.loads(sys.argv[1])
        if isinstance(data, dict) and "query" in data:
            data = data["query"]
        print("[INFO] JSON recibido correctamente.")
        print(f"[INFO] Data recibida: {data}")
        return data
    except (IndexError, json.JSONDecodeError) as e:
        print(f"[ERROR] No se recibió JSON válido: {e}", file=sys.stderr)
        sys.exit(1)


def extraer_campos(data):
    campos = {
        "id_pucp":          limpiar(data.get("id_pucp", "")),
        "tipo_cuenta":      limpiar(data.get("tipo_cuenta", "")),
        "banco":            limpiar(data.get("banco", "")),
        "cuenta":           limpiar(data.get("cuenta", "")),
        "nombre_empleado":  limpiar(data.get("nombre_empleado", "")),
        "fecha_efectiva":   limpiar(data.get("fecha_efectiva", "")),
        "apellido_paterno": limpiar(data.get("apellido_paterno", "")),
        "apellido_materno": limpiar(data.get("apellido_materno", "")),
        "primer_nombre":    limpiar(data.get("primer_nombre", "")),
        "segundo_nombre":   limpiar(data.get("segundo_nombre", "")),
    }

    print(f"[INFO] id_pucp recibido          : {campos['id_pucp']}")
    print(f"[INFO] tipo_cuenta recibido      : {campos['tipo_cuenta']}")
    print(f"[INFO] banco recibido            : {campos['banco']}")
    print(f"[INFO] cuenta recibida           : {campos['cuenta']}")
    print(f"[INFO] nombre_empleado recibido  : {campos['nombre_empleado']}")
    print(f"[INFO] fecha_efectiva recibida   : {campos['fecha_efectiva']}")

    return campos


def validar_campos(campos):
    if not USUARIO or not PASSWORD:
        raise Exception("Faltan credenciales. Usa CENTURIA_USER y CENTURIA_PASS.")
    if not campos["id_pucp"]:
        raise Exception("No se recibió id_pucp.")
    if not campos["banco"]:
        raise Exception("No se recibió banco.")
    if not campos["cuenta"]:
        raise Exception("No se recibió cuenta.")
    if not campos["nombre_empleado"]:
        raise Exception("No se recibió nombre_empleado.")
    if not campos["fecha_efectiva"]:
        raise Exception("No se recibió fecha_efectiva.")


def construir_nombre_video(campos):
    partes = [
        "CB",
        campos["apellido_paterno"],
        campos["apellido_materno"],
        campos["primer_nombre"],
        campos["segundo_nombre"],
    ]
    # "CB_MEZARINA ARCELLES DANIELA LUCÍA"
    nombre = "_".join(partes[:2]) + " " + " ".join(p for p in partes[2:] if p)
    return " ".join(nombre.split())  # elimina espacios múltiples


# ── Login ─────────────────────────────────────────────────────────────────────

def login(driver, wait):
    print("[INFO] Iniciando sesión en Centuria.")
    driver.get(URL_LOGIN)
    time.sleep(2)

    dropdown_menu = wait.until(EC.element_to_be_clickable((
        By.CSS_SELECTOR,
        "#app > main > div > div:nth-child(2) > div > form > div:nth-child(1) > div > div"
    )))
    dropdown_menu.click()
    time.sleep(1)

    dropdown_option = wait.until(EC.element_to_be_clickable((
        By.CSS_SELECTOR,
        "#app > main > div > div:nth-child(2) > div > form > div:nth-child(1) > div > ul > li:nth-child(2)"
    )))
    dropdown_option.click()
    time.sleep(1)

    campo_usuario = wait.until(EC.presence_of_element_located((By.ID, "userid")))
    campo_usuario.clear()
    campo_usuario.send_keys(USUARIO)

    campo_password = driver.find_element(By.ID, "pwd")
    campo_password.clear()
    campo_password.send_keys(PASSWORD)

    boton_login = wait.until(EC.element_to_be_clickable((
        By.CSS_SELECTOR,
        "#app > main > div > div:nth-child(2) > div > form > button"
    )))
    boton_login.click()

    time.sleep(3)
    print("[INFO] ✅ Sesión iniciada.")


# ── Flujo principal ───────────────────────────────────────────────────────────

def main():
    data = parsear_args()
    campos = extraer_campos(data)
    validar_campos(campos)

    fecha_log = parsear_fecha_efectiva(campos["fecha_efectiva"])
    print(f"[INFO] fecha_efectiva parseada a primer día del mes: {fecha_log}")

    driver, wait = crear_driver()
    recorder = Recorder(driver, construir_nombre_video(campos))

    try:
        login(driver, wait)

        print("[INFO] Navegando a Cuenta Bancaria / PYE_BANKACCT.")
        driver.get(URL_CUENTA_BANCARIA)
        time.sleep(5)

        switch_target(driver, wait)
        print("[INFO] ✅ Pantalla Cuenta Bancaria cargada.")
        print(f"[INFO] URL actual: {driver.current_url}")

        escribir_campo_id(driver, wait, "PERS_SRCH_GBL_EMPLID", campos["id_pucp"], "ID PUCP búsqueda")
        click_boton_id(driver, wait, "#ICSearch", "Buscar persona")

        switch_target(driver, wait)

        wait.until(EC.presence_of_element_located((By.ID, "PYE_BANKACCT_ACCOUNT_TYPE_PYE$0")))
        print("[INFO] ✅ Pantalla de cuenta bancaria del empleado cargada.")

        seleccionar_tipo_cuenta(driver, wait, campos["tipo_cuenta"])

        codigo_banco = resolver_codigo_banco(campos["banco"])

        click_lupa_banco(driver, wait)
        escribir_banco_en_ptmodframe_0(driver, codigo_banco)
        click_consultar_banco(driver)
        seleccionar_resultado_banco(driver, wait, codigo_banco)

        escribir_numero_cuenta(driver, wait, campos["cuenta"])
        escribir_nombre_cuenta(driver, wait, campos["nombre_empleado"])

        guardar_cambios(driver, wait, "Guardar Cuenta Bancaria")

        ir_especific_elecciones_pago_neto(driver, wait)
        escribir_tipo_proceso_nomina(driver, wait)
        escribir_fecha_efectiva_pago_neto(driver, wait, campos["fecha_efectiva"])
        seleccionar_metodo_pago_transferencia(driver, wait)
        escribir_account_id_pago_neto(driver, wait)

        escribir_porcentaje_pago_neto(driver, wait, "primera vez")
        activar_checkbox_default_pago_neto(driver, wait)
        escribir_porcentaje_pago_neto(driver, wait, "segunda vez")

        guardar_cambios(driver, wait, "Guardar Especif Elecciones Pago Neto")

        print("[INFO] ✅ Proceso completado y guardado correctamente.")
        time.sleep(10)

    except Exception as e:
        print(f"[ERROR] Error durante el proceso: {e}", file=sys.stderr)
        sys.exit(1)

    finally:
        recorder.finalizar()
        try:
            driver.quit()
            print("[INFO] Navegador cerrado.")
        except Exception:
            pass


if __name__ == "__main__":
    main()