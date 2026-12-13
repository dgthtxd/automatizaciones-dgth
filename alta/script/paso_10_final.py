"""
paso_10_final.py
Paso final del proceso de alta:
  - Guardar el registro (boton Guardar de Job Data)
  - Aceptar hasta 3 modales de aviso que puedan aparecer
  - Recibir el ID de empleado (ya extraido en paso_09) e imprimirlo como JSON
  - Hacer click en el enlace "Inicio" para cerrar la sesion de trabajo
"""

import json
import sys
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

import helpers_ps as ps


def ejecutar(vars_data, id_empleado="", nombre_persona=""):
    print("[INFO] Iniciando Paso 10 - Guardado final y cierre.")

    _guardar_job_data()
    _aceptar_modales_finales()
    _click_inicio()

    # Resultado final en JSON (lo lee n8n desde stdout)
    resultado = {"id_empleado": id_empleado, "nombre": nombre_persona}
    print(json.dumps(resultado, ensure_ascii=False))

    print("[INFO] Paso 10 completado: proceso de alta finalizado.")
    return id_empleado


# ══════════════════════════════════════════════════════════════════════════════
# Guardar Job Data
# ══════════════════════════════════════════════════════════════════════════════

def _guardar_job_data():
    print("[INFO] Guardando Job Data.")
    try:
        ps.asegurar_frame_target()
        boton_guardar = ps.wait.until(EC.presence_of_element_located((By.ID, "#ICSave")))
        ps.driver.execute_script(
            "arguments[0].scrollIntoView({block:'center'});", boton_guardar
        )
        time.sleep(0.5)
        ps.driver.execute_script(
            "arguments[0].style.border='4px solid red';", boton_guardar
        )
        time.sleep(0.5)
        ps.driver.execute_script("""
            var btn = document.getElementById('#ICSave');
            if (btn) {
                btn.focus();
                if (typeof submitAction_win0 === 'function') {
                    submitAction_win0(document.win0, '#ICSave');
                } else {
                    btn.click();
                }
            }
        """)
        time.sleep(4)
        print("[INFO] Job Data guardado.")
    except Exception as e:
        print(f"[WARN] No se pudo hacer click en Guardar: {e}", file=sys.stderr)


# ══════════════════════════════════════════════════════════════════════════════
# Aceptar modales de aviso (hasta 3 intentos)
# ══════════════════════════════════════════════════════════════════════════════

def _aceptar_modales_finales():
    """
    PeopleSoft puede mostrar entre 1 y 3 mensajes de aviso al guardar.
    Se intenta aceptar cada uno en secuencia.
    """
    descripciones = [
        "Aviso final 1 (confirmacion de alta)",
        "Aviso final 2 (advertencia adicional)",
        "Aviso final 3 (confirmacion complementaria)",
    ]
    for descripcion in descripciones:
        aceptado = ps.aceptar_modal_aviso(timeout=8, descripcion=descripcion)
        if aceptado:
            print(f"[INFO] Modal aceptado: {descripcion}")
        else:
            print(f"[INFO] No aparecio modal: {descripcion}. Continuando.")


# ══════════════════════════════════════════════════════════════════════════════
# Click en enlace "Inicio"
# ══════════════════════════════════════════════════════════════════════════════

def _click_inicio():
    print("[INFO] Haciendo click en enlace 'Inicio'.")
    try:
        ps.driver.switch_to.default_content()

        wait_inicio = WebDriverWait(ps.driver, 15)
        link_inicio = wait_inicio.until(EC.presence_of_element_located((
            By.XPATH,
            "//a[normalize-space(text())='Inicio' or @title='Inicio' or @id='PT_WORK_PT_BUTTON_1']"
        )))
        ps.driver.execute_script(
            "arguments[0].scrollIntoView({block:'center'});", link_inicio
        )
        time.sleep(0.5)
        ps.driver.execute_script(
            "arguments[0].style.border='4px solid red';", link_inicio
        )
        time.sleep(0.5)

        href = link_inicio.get_attribute("href") or ""
        if href and href != "#":
            ps.driver.get(href)
        else:
            ps.driver.execute_script("arguments[0].click();", link_inicio)

        time.sleep(3)
        print("[INFO] Click en Inicio realizado.")
    except Exception as e:
        print(f"[WARN] No se encontro el enlace 'Inicio': {e}", file=sys.stderr)
        print("[INFO] El proceso de alta finalizo igualmente.")
