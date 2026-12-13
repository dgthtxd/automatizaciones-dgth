"""
paso_03_contacto.py
Pestaña "Datos de Contacto":
  - Dirección (tipo vía, nombre, número, zona, ubigeo, referencia)
  - Teléfonos (hasta 2)
  - Correos electrónicos (PUCP + particular)
"""

import sys
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.webdriver.support import expected_conditions as EC

import helpers_ps as ps
from utils import limpiar
from mapas import MAPA_TIPO_VIA, MAPA_ZONA


def ejecutar(vars_data):
    driver = ps.driver
    wait   = ps.wait

    # ── Navegar a pestaña Datos de Contacto ───────────────────────────────────
    print("[INFO] Navegando a la pestaña Datos de Contacto.")
    driver.switch_to.default_content()
    wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))

    tab_dc = wait.until(EC.presence_of_element_located((By.ID, "ICTAB_1")))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", tab_dc)
    time.sleep(5)
    driver.execute_script("arguments[0].style.border='4px solid orange';", tab_dc)
    time.sleep(5)
    driver.execute_script("""
        var tab = document.getElementById('ICTAB_1');
        if (tab) tab.focus();
        if (typeof submitAction_win0 === 'function') {
            submitAction_win0(document.win0, '#ICPanel1');
        } else if (tab) {
            tab.click();
        }
    """)
    time.sleep(5)
    driver.switch_to.default_content()
    wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))
    print("[INFO] En pestaña Datos de Contacto.")

    # ── Dirección ─────────────────────────────────────────────────────────────
    _completar_direccion(vars_data)

    # ── Teléfonos ─────────────────────────────────────────────────────────────
    _completar_telefonos(vars_data)

    # ── Correos ───────────────────────────────────────────────────────────────
    _completar_correos(vars_data)

    print("[INFO] ✅ Paso 3 completado: datos de contacto.")


# ══════════════════════════════════════════════════════════════════════════════
# Dirección
# ══════════════════════════════════════════════════════════════════════════════

def _completar_direccion(vars_data):
    ps.click_link_peoplesoft("ADDR_HISTORY_BTN$0",            "Añadir Detalle Dirección")
    ps.click_link_peoplesoft("DERIVED_ADDR_UPDATE_ADDRESS$0", "Añadir Dirección")

    ps.driver.switch_to.default_content()
    ps.wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))

    ps.seleccionar_combo_si_tiene_valor("DERIVED_ADDRESS_ADDR_FIELD1", vars_data["tipo_via"],         MAPA_TIPO_VIA, "Tipo de vía")
    ps.escribir_si_tiene_valor(         "DERIVED_ADDRESS_ADDRESS1",     vars_data["nombre_via"],      "Nombre de vía")
    ps.escribir_si_tiene_valor(         "DERIVED_ADDRESS_ADDR_FIELD2",  vars_data["numero_via"],      "Número de vía")
    ps.escribir_si_tiene_valor(         "DERIVED_ADDRESS_ADDR_FIELD3",  vars_data["numero_dpto"],     "Número de departamento")
    ps.escribir_si_tiene_valor(         "DERIVED_ADDRESS_NUM1",         vars_data["interior"],        "Interior")
    ps.escribir_si_tiene_valor(         "DERIVED_ADDRESS_NUM2",         vars_data["manzana"],         "Manzana")
    ps.escribir_si_tiene_valor(         "DERIVED_ADDRESS_POSTAL",       vars_data["lote"],            "Lote")
    ps.escribir_si_tiene_valor(         "DERIVED_ADDRESS_ADDRESS4",     vars_data["km"],              "Kilómetro")
    ps.seleccionar_combo_si_tiene_valor("DERIVED_ADDRESS_HOUSE_TYPE",   vars_data["zona"],            MAPA_ZONA, "Zona")
    ps.escribir_si_tiene_valor(         "DERIVED_ADDRESS_ADDRESS3",     vars_data["nombre_zona"],     "Nombre de zona")
    ps.escribir_si_tiene_valor(         "DERIVED_ADDRESS_STATE",        vars_data["departamento_zona"], "Departamento zona")
    ps.escribir_si_tiene_valor(         "DERIVED_ADDRESS_CITY",         vars_data["ubigeo_zona"],     "Ubigeo zona")
    ps.escribir_si_tiene_valor(         "DERIVED_ADDRESS_ADDRESS2",     vars_data["referencia"],      "Referencia")

    time.sleep(10)

    print("[INFO] Dirección completada.")

    ps.driver.switch_to.default_content()
    ps.wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))
    ps.click_boton_peoplesoft("DERIVED_ADDRESS_OK_PB", "Aceptar dirección")
    time.sleep(5)
    ps.driver.switch_to.default_content()
    ps.wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))
    ps.click_boton_peoplesoft("#ICSave", "Aceptar / Guardar")
    time.sleep(5)
    ps.driver.switch_to.default_content()
    ps.wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))


# ══════════════════════════════════════════════════════════════════════════════
# Teléfonos
# ══════════════════════════════════════════════════════════════════════════════

def _seleccionar_tipo_telefono(id_combo, valor_tipo, descripcion=""):
    print(f"[INFO] Seleccionando tipo de teléfono {descripcion}: {valor_tipo}")
    combo = ps.wait.until(EC.element_to_be_clickable((By.ID, id_combo)))
    ps.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", combo)
    time.sleep(5)
    ps.driver.execute_script("arguments[0].style.border='4px solid green';", combo)
    time.sleep(5)
    Select(combo).select_by_value(valor_tipo)
    ps.driver.execute_script("""
        if (typeof addchg_win0 === 'function') addchg_win0(arguments[0]);
        arguments[0].dispatchEvent(new Event('input',  {bubbles:true}));
        arguments[0].dispatchEvent(new Event('change', {bubbles:true}));
        arguments[0].dispatchEvent(new Event('blur',   {bubbles:true}));
    """, combo)
    time.sleep(5)


def _escribir_telefono(id_campo, valor, descripcion=""):
    print(f"[INFO] Escribiendo teléfono {descripcion}: {valor}")
    campo = ps.wait.until(EC.element_to_be_clickable((By.ID, id_campo)))
    ps.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", campo)
    time.sleep(5)
    ps.driver.execute_script("arguments[0].style.border='4px solid blue';", campo)
    time.sleep(5)
    campo.clear()
    campo.send_keys(valor)
    ps.driver.execute_script("""
        if (typeof addchg_win0 === 'function') addchg_win0(arguments[0]);
        arguments[0].dispatchEvent(new Event('input',  {bubbles:true}));
        arguments[0].dispatchEvent(new Event('change', {bubbles:true}));
        arguments[0].dispatchEvent(new Event('blur',   {bubbles:true}));
    """, campo)
    time.sleep(5)


def _marcar_checkbox_preferido(id_checkbox, descripcion=""):
    print(f"[INFO] Marcando checkbox preferido: {descripcion}")
    checkbox = ps.wait.until(EC.presence_of_element_located((By.ID, id_checkbox)))
    ps.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", checkbox)
    time.sleep(5)
    ps.driver.execute_script("arguments[0].style.border='4px solid purple';", checkbox)
    time.sleep(5)
    if not checkbox.is_selected():
        ps.driver.execute_script("""
            var chk = arguments[0];
            chk.checked = true;
            if (typeof addchg_win0 === 'function') addchg_win0(chk);
            chk.dispatchEvent(new Event('click',  {bubbles:true}));
            chk.dispatchEvent(new Event('change', {bubbles:true}));
        """, checkbox)
        time.sleep(5)
    else:
        print("[INFO] El checkbox preferido ya estaba marcado.")


def _click_anadir_fila_telefono():
    print("[INFO] Añadiendo fila adicional de teléfono.")
    ps.driver.switch_to.default_content()
    ps.wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))
    boton_mas = ps.wait.until(EC.presence_of_element_located((By.ID, "PERSONAL_PHONE$new$0$$0")))
    ps.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", boton_mas)
    time.sleep(5)
    ps.driver.execute_script("arguments[0].style.border='4px solid red';", boton_mas)
    time.sleep(5)
    ps.driver.execute_script("""
        var btn = document.getElementById('PERSONAL_PHONE$new$0$$0');
        if (btn) {
            btn.focus();
            if (typeof submitAction_win0 === 'function') {
                submitAction_win0(document.win0, 'PERSONAL_PHONE$new$0$$0');
            } else {
                btn.click();
            }
        }
    """)
    time.sleep(5)
    ps.driver.switch_to.default_content()
    ps.wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))


def _completar_telefonos(vars_data):
    t1 = limpiar(vars_data["telefono1"])
    t2 = limpiar(vars_data["telefono2"])
    print(f"[INFO] Teléfono 1: {t1}")
    print(f"[INFO] Teléfono 2: {t2}")

    if t1:
        _seleccionar_tipo_telefono("PERSONAL_PHONE_PHONE_TYPE$0", "CAMP", "Fila 0 - Particular")
        _escribir_telefono("PERSONAL_PHONE_PHONE$0", t1, "Fila 0")
        _marcar_checkbox_preferido("PERSONAL_PHONE_PREF_PHONE_FLAG$0", "Fila 0")
        if t2:
            ps.driver.switch_to.default_content()
            ps.wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))
            if not len(ps.driver.find_elements(By.ID, "PERSONAL_PHONE_PHONE_TYPE$1")) > 0:
                _click_anadir_fila_telefono()
            _seleccionar_tipo_telefono("PERSONAL_PHONE_PHONE_TYPE$1", "BUSN", "Fila 1 - Domicilio")
            _escribir_telefono("PERSONAL_PHONE_PHONE$1", t2, "Fila 1")
    elif t2:
        _seleccionar_tipo_telefono("PERSONAL_PHONE_PHONE_TYPE$0", "BUSN", "Fila 0 - Domicilio")
        _escribir_telefono("PERSONAL_PHONE_PHONE$0", t2, "Fila 0")
        _marcar_checkbox_preferido("PERSONAL_PHONE_PREF_PHONE_FLAG$0", "Fila 0")
    else:
        print("[INFO] No se recibió teléfono 1 ni teléfono 2.")
    time.sleep(5)
    print("[INFO] Sección teléfonos completada.")


# ══════════════════════════════════════════════════════════════════════════════
# Correos electrónicos
# ══════════════════════════════════════════════════════════════════════════════

def _seleccionar_tipo_correo_robusto(id_combo, valor_tipo, descripcion=""):
    print(f"[INFO] Seleccionando tipo de correo {descripcion}: {valor_tipo}")
    ps.asegurar_frame_target()
    combo = ps.wait.until(EC.presence_of_element_located((By.ID, id_combo)))
    ps.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", combo)
    time.sleep(5)
    ps.driver.execute_script("arguments[0].style.border='4px solid green';", combo)
    time.sleep(5)
    try:
        Select(combo).select_by_value(valor_tipo)
        time.sleep(5)
    except Exception as e:
        print(f"[WARN] Select normal falló para {id_combo}: {e}", file=sys.stderr)
    ps.driver.execute_script("""
        var combo = arguments[0]; var valor = arguments[1];
        combo.value = valor;
        for (var i = 0; i < combo.options.length; i++) {
            combo.options[i].selected = (combo.options[i].value === valor);
        }
        if (typeof addchg_win0 === 'function') addchg_win0(combo);
        try { if (typeof doEdits_win0==='function') doEdits_win0(combo,'','N','N','N','N','Y','Y',0); } catch(e){}
        combo.dispatchEvent(new Event('input',  {bubbles:true}));
        combo.dispatchEvent(new Event('change', {bubbles:true}));
        combo.dispatchEvent(new Event('blur',   {bubbles:true}));
    """, combo, valor_tipo)
    time.sleep(5)


def _escribir_correo_robusto(id_campo, valor, descripcion=""):
    print(f"[INFO] Escribiendo correo {descripcion}: {valor}")
    ps.asegurar_frame_target()
    campo = ps.wait.until(EC.element_to_be_clickable((By.ID, id_campo)))
    ps.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", campo)
    time.sleep(5)
    ps.driver.execute_script("arguments[0].style.border='4px solid blue';", campo)
    time.sleep(5)
    campo.clear()
    campo.send_keys(valor)
    ps.driver.execute_script("""
        var campo = arguments[0];
        if (typeof addchg_win0 === 'function') addchg_win0(campo);
        campo.dispatchEvent(new Event('input',  {bubbles:true}));
        campo.dispatchEvent(new Event('change', {bubbles:true}));
        campo.dispatchEvent(new Event('blur',   {bubbles:true}));
    """, campo)
    time.sleep(5)


def _marcar_checkbox_correo_preferido(id_checkbox, descripcion=""):
    print(f"[INFO] Marcando checkbox de correo preferido: {descripcion}")
    ps.asegurar_frame_target()
    checkbox = ps.wait.until(EC.presence_of_element_located((By.ID, id_checkbox)))
    ps.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", checkbox)
    time.sleep(5)
    ps.driver.execute_script("arguments[0].style.border='4px solid purple';", checkbox)
    time.sleep(5)
    if not checkbox.is_selected():
        ps.driver.execute_script("arguments[0].click();", checkbox)
        time.sleep(5)
        ps.asegurar_frame_target()
    else:
        print("[INFO] El checkbox de correo preferido ya estaba marcado.")


def _click_anadir_fila_correo():
    print("[INFO] Añadiendo fila adicional de correo.")
    ps.asegurar_frame_target()
    boton_mas = ps.wait.until(EC.presence_of_element_located((By.ID, "EMAIL_ADDRESSES$new$0$$0")))
    ps.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", boton_mas)
    time.sleep(5)
    ps.driver.execute_script("arguments[0].style.border='4px solid red';", boton_mas)
    time.sleep(5)
    ps.driver.execute_script("""
        var btn = document.getElementById('EMAIL_ADDRESSES$new$0$$0');
        if (btn) {
            btn.focus();
            if (typeof submitAction_win0 === 'function') {
                submitAction_win0(document.win0, 'EMAIL_ADDRESSES$new$0$$0');
            } else {
                btn.click();
            }
        }
    """)
    time.sleep(5)
    ps.asegurar_frame_target()


def _verificar_y_corregir_correo_fila(fila, tipo_correo, correo):
    id_combo = f"EMAIL_ADDRESSES_E_ADDR_TYPE${fila}"
    id_email = f"EMAIL_ADDRESSES_EMAIL_ADDR${fila}"
    ps.asegurar_frame_target()
    combo = ps.wait.until(EC.presence_of_element_located((By.ID, id_combo)))
    campo = ps.wait.until(EC.presence_of_element_located((By.ID, id_email)))
    valor_combo = combo.get_attribute("value")
    valor_email = campo.get_attribute("value")
    print(f"[INFO] Verificación fila {fila}: Tipo={valor_combo} | Email={valor_email}")
    if valor_combo != tipo_correo:
        print(f"[WARN] Tipo correo fila {fila} incorrecto. Corrigiendo.", file=sys.stderr)
        _seleccionar_tipo_correo_robusto(id_combo, tipo_correo, f"Fila {fila} corrección")
    if valor_email != correo:
        print(f"[WARN] Correo fila {fila} incorrecto. Corrigiendo.", file=sys.stderr)
        _escribir_correo_robusto(id_email, correo, f"Fila {fila} corrección")


def _completar_correos(vars_data):
    cp  = limpiar(vars_data["correo_pucp"])
    cpa = limpiar(vars_data["correo_particular"])
    print(f"[INFO] Correo PUCP: {cp}")
    print(f"[INFO] Correo particular: {cpa}")

    if cp:
        _seleccionar_tipo_correo_robusto("EMAIL_ADDRESSES_E_ADDR_TYPE$0", "CAMP", "Fila 0 - Campus")
        _escribir_correo_robusto("EMAIL_ADDRESSES_EMAIL_ADDR$0", cp, "Fila 0 - PUCP")
        _marcar_checkbox_correo_preferido("EMAIL_ADDRESSES_PREF_EMAIL_FLAG$0", "Fila 0 - PUCP")
        _verificar_y_corregir_correo_fila(0, "CAMP", cp)
        if cpa:
            ps.asegurar_frame_target()
            if not len(ps.driver.find_elements(By.ID, "EMAIL_ADDRESSES_E_ADDR_TYPE$1")) > 0:
                _click_anadir_fila_correo()
            _seleccionar_tipo_correo_robusto("EMAIL_ADDRESSES_E_ADDR_TYPE$1", "HOME", "Fila 1 - Particular")
            _escribir_correo_robusto("EMAIL_ADDRESSES_EMAIL_ADDR$1", cpa, "Fila 1 - Particular")
            _verificar_y_corregir_correo_fila(1, "HOME", cpa)
    elif cpa:
        _seleccionar_tipo_correo_robusto("EMAIL_ADDRESSES_E_ADDR_TYPE$0", "HOME", "Fila 0 - Particular")
        _escribir_correo_robusto("EMAIL_ADDRESSES_EMAIL_ADDR$0", cpa, "Fila 0 - Particular")
        _marcar_checkbox_correo_preferido("EMAIL_ADDRESSES_PREF_EMAIL_FLAG$0", "Fila 0 - Particular")
        _verificar_y_corregir_correo_fila(0, "HOME", cpa)
    else:
        print("[INFO] No se recibió correo PUCP ni particular.")

    time.sleep(5)
    print("[INFO] Sección correos completada.")
