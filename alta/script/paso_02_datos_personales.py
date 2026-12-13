"""
paso_02_datos_personales.py
Completa la sección de Datos Personales:
  - Nombre (primer, segundo, apellidos, prefijo)
  - Fecha de nacimiento, país, departamento, ubigeo
  - Sexo, nivel de estudios, estado civil, idioma
  - Tipo y número de documento (DNI / CE / PAS)
  - Fila CUSPP (si aplica)
"""

import sys
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

import helpers_ps as ps
from utils import limpiar, normalizar_texto
from mapas import (
    MAPA_PREFIJO, MAPA_SEXO, MAPA_NIVEL_ESTUDIOS,
    MAPA_ESTADO_CIVIL, MAPA_TIPO_DOCUMENTO,
)


def ejecutar(vars_data):
    driver = ps.driver
    wait   = ps.wait

    # ── Click en "Añadir Nombre" ──────────────────────────────────────────────
    driver.switch_to.default_content()
    wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))

    boton_anadir_nombre = wait.until(EC.presence_of_element_located((
        By.ID, "DERIVED_NM_LVL2_UPDATE_NAME_BTN$0"
    )))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", boton_anadir_nombre)
    time.sleep(0.5)
    driver.execute_script("arguments[0].style.border='4px solid red';", boton_anadir_nombre)
    time.sleep(0.5)
    driver.execute_script("""
        var btn = document.getElementById('DERIVED_NM_LVL2_UPDATE_NAME_BTN$0');
        if (btn) {
            btn.focus();
            var evt = new MouseEvent('click', {bubbles:true, cancelable:true, view:window});
            if (typeof submitAction_win0 === 'function') {
                submitAction_win0(document.win0, btn.id, evt);
            } else {
                btn.click();
            }
        }
    """)
    time.sleep(2)

    # ── Campos de nombre ──────────────────────────────────────────────────────
    ps.escribir_campo_people_soft("DERIVED_CORE_NM_FIRST_NAME",       vars_data["primer_nombre"])
    ps.escribir_campo_people_soft("DERIVED_CORE_NM_MIDDLE_NAME",      vars_data["segundo_nombre"])
    ps.escribir_campo_people_soft("DERIVED_CORE_NM_LAST_NAME",        vars_data["apellido_paterno"])
    ps.escribir_campo_people_soft("DERIVED_CORE_NM_SECOND_LAST_NAME", vars_data["apellido_materno"])
    time.sleep(1)

    # ── Prefijo ───────────────────────────────────────────────────────────────
    _seleccionar_prefijo(vars_data["prefijo"])

    # ── Actualizar nombre y aceptar ───────────────────────────────────────────
    ps.click_boton_peoplesoft("DERIVED_NM_LVL2_REFRESH_NM_BTN", "Actualizar Nom")
    ps.click_boton_peoplesoft("#ICSave", "Aceptar")
    time.sleep(3)

    # ── Datos personales: fecha nacimiento, país, sexo, estudios, estado civil ─
    driver.switch_to.default_content()
    wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))

    ps.escribir_campo_people_soft("PERSON_BIRTHDATE",    vars_data["fecha_nacimiento"])
    ps.escribir_campo_people_soft("PERSON_BIRTHCOUNTRY", vars_data["pais_origen"])

    if vars_data["pais_origen"].upper() == "PER":
        print("[INFO] País origen es PER. Se completará departamento y ubigeo.")
        ps.escribir_campo_people_soft("PERSON_BIRTHSTATE", vars_data["departamento"])
        ps.escribir_campo_people_soft("PERSON_BIRTHPLACE",  vars_data["ubigeo"])
    else:
        print(f"[INFO] País origen es {vars_data['pais_origen']}. No se completa departamento ni ubigeo.")

    _seleccionar_sexo(vars_data["sexo"])
    _seleccionar_nivel_estudios(vars_data["ultimo_nivel_estudios"])
    _seleccionar_estado_civil(vars_data["estado_civil"])

    ps.seleccionar_combo_people_soft_por_value("PERS_DATA_EFFDT_LANG_CD$0", "ESP", "Idioma - Español")
    time.sleep(1)

    # ── Tipo y número de documento ────────────────────────────────────────────
    _completar_documento(vars_data)

    # ── Fila CUSPP ────────────────────────────────────────────────────────────
    _completar_cuspp(vars_data)

    print("[INFO] ✅ Paso 2 completado: datos personales.")


# ══════════════════════════════════════════════════════════════════════════════
# Funciones privadas del paso
# ══════════════════════════════════════════════════════════════════════════════

def _seleccionar_prefijo(prefijo_original):
    prefijo_limpio = limpiar(prefijo_original).upper()
    if not prefijo_limpio:
        print("[INFO] No se recibió prefijo. Se deja el combo vacío.")
        return
    valor_prefijo = MAPA_PREFIJO.get(prefijo_limpio, "")
    if not valor_prefijo:
        print(f"[WARN] Prefijo no encontrado en el mapa: {prefijo_original}", file=sys.stderr)
        return
    print(f"[INFO] Seleccionando prefijo: {prefijo_original} -> {valor_prefijo}")
    combo = ps.wait.until(EC.element_to_be_clickable((By.ID, "DERIVED_CORE_NM_NAME_PREFIX")))
    ps.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", combo)
    time.sleep(0.3)
    ps.driver.execute_script("arguments[0].style.border='4px solid green';", combo)
    time.sleep(0.3)
    Select(combo).select_by_value(valor_prefijo)
    ps.driver.execute_script("""
        arguments[0].dispatchEvent(new Event('input',  {bubbles:true}));
        arguments[0].dispatchEvent(new Event('change', {bubbles:true}));
        arguments[0].dispatchEvent(new Event('blur',   {bubbles:true}));
    """, combo)
    time.sleep(0.5)


def _seleccionar_sexo(sexo):
    sexo_limpio = normalizar_texto(sexo)
    valor_sexo  = MAPA_SEXO.get(sexo_limpio, "")
    if not valor_sexo:
        print(f"[WARN] Sexo no reconocido: {sexo}", file=sys.stderr)
        return

    print(f"[INFO] Seleccionando sexo: {sexo} -> {valor_sexo}")
    combo = ps.wait.until(EC.presence_of_element_located((By.ID, "PERS_DATA_EFFDT_SEX$0")))
    ps.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", combo)
    time.sleep(1)

    combo = ps.wait.until(EC.presence_of_element_located((By.ID, "PERS_DATA_EFFDT_SEX$0")))
    try:
        ps.driver.execute_script("arguments[0].style.border='4px solid green';", combo)
    except Exception:
        pass

    Select(combo).select_by_value(valor_sexo)

    # Guardar referencia al siguiente combo para detectar el refresh del DOM
    try:
        combo_siguiente = ps.driver.find_element(
            By.ID, "PERS_DATA_EFFDT_HIGHEST_EDUC_LVL$0"
        )
    except Exception:
        combo_siguiente = None

    # Disparar callbacks de PeopleSoft
    ps.driver.execute_script("""
        var combo = arguments[0]; var valor = arguments[1];
        combo.value = valor;
        for (var i = 0; i < combo.options.length; i++) {
            combo.options[i].selected = (combo.options[i].value === valor);
        }
        if (typeof addchg_win0 === 'function') addchg_win0(combo);
        combo.dispatchEvent(new Event('input',  {bubbles:true}));
        combo.dispatchEvent(new Event('change', {bubbles:true}));
        combo.dispatchEvent(new Event('blur',   {bubbles:true}));
    """, combo, valor_sexo)

    # Esperar que el AJAX de PS termine usando staleness en lugar de time.sleep fijo
    if combo_siguiente is not None:
        try:
            WebDriverWait(ps.driver, 10).until(EC.staleness_of(combo_siguiente))
            print("[INFO] DOM refrescado tras selección de sexo.")
        except Exception:
            print("[INFO] Sin staleness detectado. AJAX ya completó.")

    # Volver al frame y esperar que el combo siguiente esté listo para interactuar
    ps.driver.switch_to.default_content()
    ps.wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))
    ps.wait.until(EC.element_to_be_clickable((By.ID, "PERS_DATA_EFFDT_HIGHEST_EDUC_LVL$0")))

    # Verificar que PS aceptó el valor de sexo
    combo_post = ps.driver.find_elements(By.ID, "PERS_DATA_EFFDT_SEX$0")
    if combo_post:
        val_post = combo_post[0].get_attribute("value") or ""
        if val_post != valor_sexo:
            print(
                f"[WARN] Sexo no quedó seleccionado "
                f"(esperado: {valor_sexo}, actual: '{val_post}'). Reintentando...",
                file=sys.stderr
            )
            combo_post[0].find_element(By.XPATH, f".//option[@value='{valor_sexo}']").click()
            time.sleep(0.5)


def _seleccionar_nivel_estudios(nivel):
    nivel_limpio = normalizar_texto(nivel)
    valor = MAPA_NIVEL_ESTUDIOS.get(nivel_limpio, "")
    if valor:
        ps.seleccionar_combo_people_soft_por_value(
            "PERS_DATA_EFFDT_HIGHEST_EDUC_LVL$0", valor, "Último nivel de estudios"
        )
    else:
        print(f"[WARN] Nivel de estudios no reconocido: {nivel}", file=sys.stderr)


def _seleccionar_estado_civil(estado_civil):
    estado_limpio = normalizar_texto(estado_civil)

    if estado_limpio == "CONVIVIENTE":
        estado_limpio = "SOLTERO"

    valor = MAPA_ESTADO_CIVIL.get(estado_limpio, "")

    if valor:
        ps.seleccionar_combo_people_soft_por_value(
            "PERS_DATA_EFFDT_MAR_STATUS$0", valor, "Estado civil"
        )
    else:
        print(f"[WARN] Estado civil no reconocido: {estado_civil}", file=sys.stderr)


def _completar_documento(vars_data):
    driver = ps.driver
    wait   = ps.wait

    tipo_documento_limpio = normalizar_texto(vars_data["tipo_documento"])
    valor_tipo_doc        = MAPA_TIPO_DOCUMENTO.get(tipo_documento_limpio, "")
    pais_origen_limpio    = normalizar_texto(vars_data["pais_origen"])
    es_peruano            = pais_origen_limpio in ["PER", "PERU", "PERÚ"]

    if valor_tipo_doc in ["PAS", "CE"] and es_peruano:
        print(
            f"[WARN] Tipo de documento {vars_data['tipo_documento']} solo aplica para extranjeros. "
            f"Se usará DNI.", file=sys.stderr
        )
        valor_tipo_doc = "DNI"

    if valor_tipo_doc:
        print(f"[INFO] Seleccionando tipo de documento: {vars_data['tipo_documento']} -> {valor_tipo_doc}")
        combo_tipo_doc = wait.until(EC.element_to_be_clickable((By.ID, "PERS_NID_NATIONAL_ID_TYPE$0")))
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", combo_tipo_doc)
        time.sleep(0.3)
        driver.execute_script("arguments[0].style.border='4px solid green';", combo_tipo_doc)
        time.sleep(0.3)
        Select(combo_tipo_doc).select_by_value(valor_tipo_doc)
        driver.execute_script("""
            if (typeof addchg_win0 === 'function') addchg_win0(arguments[0]);
            arguments[0].dispatchEvent(new Event('input',  {bubbles:true}));
            arguments[0].dispatchEvent(new Event('change', {bubbles:true}));
            arguments[0].dispatchEvent(new Event('blur',   {bubbles:true}));
        """, combo_tipo_doc)
        time.sleep(2)
        driver.switch_to.default_content()
        wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))
    elif vars_data["tipo_documento"]:
        print(f"[WARN] Tipo de documento no reconocido: {vars_data['tipo_documento']}", file=sys.stderr)
    else:
        print("[INFO] No se recibió tipo de documento.")

    if vars_data["dni"]:
        ps.escribir_campo_people_soft("DERIVED_HR_NID_SPECIAL_CHAR$0", vars_data["dni"])
    else:
        print("[INFO] No se recibió número de documento. Se deja vacío.")


def _completar_cuspp(vars_data):
    driver = ps.driver
    wait   = ps.wait

    tipo_puesto_limpio           = normalizar_texto(vars_data["tipo_puesto"])
    se_encuentra_afiliado_limpio = normalizar_texto(vars_data["se_encuentra_afiliado"])

    if tipo_puesto_limpio == "PRACTICANTE":
        print("[INFO] Tipo de puesto es Practicante. No se añade fila CUSPP.")
        return

    if se_encuentra_afiliado_limpio != "SI":
        print("[INFO] se_encuentra_afiliado es No. No se añade fila CUSPP.")
        return

    driver.switch_to.default_content()
    wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))

    existe_fila_cuspp = len(driver.find_elements(By.ID, "PERS_NID_NATIONAL_ID_TYPE$1")) > 0

    if not existe_fila_cuspp:
        boton_af = wait.until(EC.presence_of_element_located((By.ID, "PERS_NID$new$0$$0")))
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", boton_af)
        time.sleep(0.5)
        driver.execute_script("arguments[0].style.border='4px solid red';", boton_af)
        time.sleep(0.5)
        driver.execute_script("""
            var btn = document.getElementById('PERS_NID$new$0$$0');
            if (btn) {
                btn.focus();
                if (typeof submitAction_win0 === 'function') {
                    submitAction_win0(document.win0, 'PERS_NID$new$0$$0');
                } else {
                    btn.click();
                }
            }
        """)
        time.sleep(3)
        driver.switch_to.default_content()
        wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))

    print("[INFO] Seleccionando CUSPP en segunda fila.")
    combo_cuspp = wait.until(EC.element_to_be_clickable((By.ID, "PERS_NID_NATIONAL_ID_TYPE$1")))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", combo_cuspp)
    time.sleep(0.3)
    driver.execute_script("arguments[0].style.border='4px solid green';", combo_cuspp)
    time.sleep(0.3)
    Select(combo_cuspp).select_by_value("USP")
    driver.execute_script("""
        if (typeof addchg_win0 === 'function') addchg_win0(arguments[0]);
        arguments[0].dispatchEvent(new Event('input',  {bubbles:true}));
        arguments[0].dispatchEvent(new Event('change', {bubbles:true}));
        arguments[0].dispatchEvent(new Event('blur',   {bubbles:true}));
    """, combo_cuspp)
    time.sleep(2)
    driver.switch_to.default_content()
    wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))

    if vars_data["cuspp"]:
        ps.escribir_campo_people_soft("DERIVED_HR_NID_SPECIAL_CHAR$1", vars_data["cuspp"])
    else:
        print("[INFO] se_encuentra_afiliado es SI pero no se recibió CUSPP.")