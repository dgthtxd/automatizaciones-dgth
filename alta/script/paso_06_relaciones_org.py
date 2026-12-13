"""
paso_06_relaciones_org.py
Pestaña "Relaciones Organizativas":
  - Marcar checkbox Empleado y añadir relación
  - Esperar carga de Job Data
  - Completar fecha efectiva y posición
  - Click en "Sustituir Datos Posición"
"""

import sys
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException  # ✅ añadido para el fix

import helpers_ps as ps
from utils import limpiar, normalizar_fecha_peoplesoft_us


def ejecutar(vars_data):
    # ── Navegar a Relaciones Organizativas ────────────────────────────────────
    print("[INFO] Navegando a pestaña Relaciones Organizativas.")
    ps.asegurar_frame_target()

    try:
        tab_rel_org = ps.wait.until(EC.presence_of_element_located((
            By.XPATH,
            "//li[contains(@class,'ps_tab') and contains(.,'Relaciones Org')]"
            "|//a[contains(text(),'Relaciones Org')]"
            "|//td[contains(@class,'PSTAB') and contains(.,'Relaciones Org')]"
        )))
        ps.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", tab_rel_org)
        time.sleep(0.4)
        ps.driver.execute_script("arguments[0].style.border='4px solid orange';", tab_rel_org)
        time.sleep(0.4)
        print("[INFO] Tab Relaciones Organizativas encontrado por texto.")
    except Exception:
        print("[WARN] Tab Relaciones Organizativas no encontrado por texto.", file=sys.stderr)

    ps.driver.execute_script("""
        var paneles = ['#ICPanel4', '#ICPanel3', '#ICPanel5'];
        var disparado = false;
        for (var i = 0; i < paneles.length && !disparado; i++) {
            var links = document.querySelectorAll('a, td');
            for (var j = 0; j < links.length; j++) {
                var oc = links[j].getAttribute('onclick') || '';
                if (oc.indexOf(paneles[i]) !== -1 &&
                    (links[j].textContent || '').indexOf('Relaciones') !== -1) {
                    if (typeof submitAction_win0 === 'function') {
                        submitAction_win0(document.win0, paneles[i]);
                    } else {
                        links[j].click();
                    }
                    disparado = true;
                    break;
                }
            }
        }
        if (!disparado && typeof submitAction_win0 === 'function') {
            submitAction_win0(document.win0, '#ICPanel4');
        }
    """)
    time.sleep(4)
    ps.asegurar_frame_target()

    ps.wait.until(EC.presence_of_element_located((By.ID, "DERIVED_HCR_PER_DERIVED_EMP")))
    print("[INFO] Checkbox Empleado encontrado. En Relaciones Organizativas.")

    ps.set_checkbox_people_soft("DERIVED_HCR_PER_DERIVED_EMP", True, "Empleado")
    ps.click_boton_people_soft_robusto("DERIVED_HCR_PER_ADD_INSTANCE_LINK", "Añadir Relación")
    ps.aceptar_mensaje_peoplesoft_si_aparece()

    # ── Esperar carga de Job Data ─────────────────────────────────────────────
    # ✅ FIX: eliminado time.sleep(10) + dos try/except silenciosos
    #         reemplazados por un único WebDriverWait de 60s que lanza error claro
    ps.driver.switch_to.default_content()

    try:
        wait_largo = WebDriverWait(ps.driver, 60)
        wait_largo.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))
        wait_largo.until(EC.presence_of_element_located((By.ID, "JOB_EFFDT$0")))
        print("[INFO] Campo JOB_EFFDT$0 encontrado. Job Data listo.")
    except TimeoutException:
        raise RuntimeError("[FATAL] Job Data no cargó en 60s. Proceso abortado.")

    time.sleep(2)

    # ── Job Data: fecha efectiva ───────────────────────────────────────────────
    fecha_efectiva_us = normalizar_fecha_peoplesoft_us(vars_data["fecha_efectiva"])
    print(f"[INFO] JOB_EFFDT$0: {fecha_efectiva_us}")

    ps.asegurar_frame_target()
    campo_fecha_ef = ps.wait.until(EC.element_to_be_clickable((By.ID, "JOB_EFFDT$0")))
    ps.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", campo_fecha_ef)
    time.sleep(0.4)
    ps.driver.execute_script("arguments[0].style.border='4px solid blue';", campo_fecha_ef)
    time.sleep(0.3)
    ps.driver.execute_script("arguments[0].value = '';", campo_fecha_ef)
    campo_fecha_ef.clear()
    campo_fecha_ef.send_keys(fecha_efectiva_us)
    ps.driver.execute_script("""
        var c = arguments[0];
        if (typeof addchg_win0 === 'function') addchg_win0(c);
        c.dispatchEvent(new Event('input',  {bubbles:true}));
        c.dispatchEvent(new Event('change', {bubbles:true}));
        c.dispatchEvent(new Event('blur',   {bubbles:true}));
    """, campo_fecha_ef)
    time.sleep(1)

    # ── Job Data: posición ────────────────────────────────────────────────────
    posicion_limpia = limpiar(vars_data["posicion"])
    print(f"[INFO] JOB_POSITION_NBR$0: {posicion_limpia}")

    ps.asegurar_frame_target()
    campo_pos = ps.wait.until(EC.element_to_be_clickable((By.ID, "JOB_POSITION_NBR$0")))
    ps.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", campo_pos)
    time.sleep(0.4)
    ps.driver.execute_script("arguments[0].style.border='4px solid blue';", campo_pos)
    time.sleep(0.3)
    ps.driver.execute_script("arguments[0].value = '';", campo_pos)
    campo_pos.clear()
    campo_pos.send_keys(posicion_limpia)
    ps.driver.execute_script("""
        var c = arguments[0];
        if (typeof addchg_win0 === 'function') addchg_win0(c);
        c.dispatchEvent(new Event('input',  {bubbles:true}));
        c.dispatchEvent(new Event('change', {bubbles:true}));
        c.dispatchEvent(new Event('blur',   {bubbles:true}));
    """, campo_pos)
    time.sleep(1)

    # ── Sustituir Datos Posición ──────────────────────────────────────────────
    print("[INFO] Click en 'Sustituir Datos Posn'.")
    ps.asegurar_frame_target()
    boton_sust = ps.wait.until(EC.presence_of_element_located((By.ID, "JOB_POSITION_OVERRIDE$0")))
    ps.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", boton_sust)
    time.sleep(0.5)
    ps.driver.execute_script("arguments[0].style.border='4px solid red';", boton_sust)
    time.sleep(0.5)
    ps.driver.execute_script("""
        var btn = document.getElementById('JOB_POSITION_OVERRIDE$0');
        if (btn) {
            btn.focus();
            if (typeof submitAction_win0 === 'function') {
                submitAction_win0(document.win0, btn.id, event);
            } else {
                btn.click();
            }
        }
    """)
    time.sleep(4)
    ps.asegurar_frame_target()
    print("[INFO] ✅ Paso 6 completado: relaciones organizativas y job data.")