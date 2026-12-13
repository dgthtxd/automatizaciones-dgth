"""
paso_04_pensiones.py
Pestaña "Sistema de Pensiones":
  - Fecha efectiva (hoy)
  - Sistema pensionario (ONP / AFP / Sin régimen)
  - Fecha de inscripción al SP
"""

import sys
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.webdriver.support import expected_conditions as EC

import helpers_ps as ps
from utils import limpiar, normalizar_texto, fecha_inscripcion_es_valida, obtener_anio_fecha, normalizar_fecha_peoplesoft_us
from mapas import MAPA_SISTEMA_PENSIONES_BASE, MAPA_SISTEMA_PENSIONES_II

def ejecutar(vars_data):
    print("[INFO] Navegando a pestaña Sistema de Pensiones.")
    ps.asegurar_frame_target()

    tab_sp = ps.wait.until(EC.presence_of_element_located((By.ID, "ICTAB_2")))
    ps.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", tab_sp)
    time.sleep(0.5)
    ps.driver.execute_script("arguments[0].style.border='4px solid orange';", tab_sp)
    time.sleep(0.5)
    ps.driver.execute_script("""
        var tab = document.getElementById('ICTAB_2');
        if (tab) tab.focus();
        if (typeof submitAction_win0 === 'function') {
            submitAction_win0(document.win0, '#ICPanel2');
        } else if (tab) {
            tab.click();
        }
    """)
    time.sleep(3)
    ps.asegurar_frame_target()
    print("[INFO] En pestaña Sistema de Pensiones.")

    # Fecha efectiva SP = hoy
    fecha_efectiva_sp = normalizar_fecha_peoplesoft_us(vars_data["fecha_efectiva"])
    print(f"[INFO] Fecha efectiva SP: {fecha_efectiva_sp}")
    ps.escribir_campo_people_soft("DERIVED_HCR_PER_EFFDT_NEW$10$$0", fecha_efectiva_sp)

    # Sistema pensionario
    tipo_puesto_limpio               = normalizar_texto(vars_data["tipo_puesto"])
    se_encuentra_afiliado_limpio     = normalizar_texto(vars_data["se_encuentra_afiliado"])
    se_encuentra_afiliado_spp_limpio = normalizar_texto(vars_data["se_encuentra_afiliado_spp"])
    sistema_desea_inscrito_limpio    = normalizar_texto(vars_data["sistema_desea_inscrito"])
    sistema_pensionario_limpio       = normalizar_texto(vars_data["sistema_pensionario"])

    if tipo_puesto_limpio == "PRACTICANTE":
        _seleccionar_sistema_pensionario("SIN REGIMEN PENSIONARIO", vars_data)
    else:
        if se_encuentra_afiliado_spp_limpio == "NO" and sistema_desea_inscrito_limpio:
            _seleccionar_sistema_pensionario("SISTEMA NACIONAL DE PENSIONES", vars_data)
        elif se_encuentra_afiliado_limpio == "NO":
            if sistema_desea_inscrito_limpio:
                _seleccionar_sistema_pensionario(vars_data["sistema_desea_inscrito"], vars_data)
            else:
                print("[WARN] se_encuentra_afiliado=NO pero sin sistema_desea_inscrito.", file=sys.stderr)
        elif se_encuentra_afiliado_limpio == "SI":
            if sistema_pensionario_limpio:
                _seleccionar_sistema_pensionario(vars_data["sistema_pensionario"], vars_data)
            else:
                print("[WARN] se_encuentra_afiliado=SI pero sin sistema_pensionario.", file=sys.stderr)
        else:
            print(f"[WARN] se_encuentra_afiliado no reconocido: {vars_data['se_encuentra_afiliado']}", file=sys.stderr)
            if sistema_desea_inscrito_limpio:
                _seleccionar_sistema_pensionario(vars_data["sistema_desea_inscrito"], vars_data)
            elif sistema_pensionario_limpio:
                _seleccionar_sistema_pensionario(vars_data["sistema_pensionario"], vars_data)

    # Fecha inscripción SP
    fecha_inscripcion_limpia = limpiar(vars_data["fecha_inscripcion"])
    if tipo_puesto_limpio == "PRACTICANTE":
        ps.limpiar_campo_people_soft("QQ_SISPEN_QQ_FECALL$0", "Inscripción a SP")
    elif fecha_inscripcion_es_valida(fecha_inscripcion_limpia):
        ps.escribir_campo_people_soft("QQ_SISPEN_QQ_FECALL$0", fecha_inscripcion_limpia)
    else:
        print(f"[INFO] Fecha inscripción inválida/vacía: '{fecha_inscripcion_limpia}'. Se limpia.")
        ps.limpiar_campo_people_soft("QQ_SISPEN_QQ_FECALL$0", "Inscripción a SP")

    print("[INFO] ✅ Paso 4 completado: sistema de pensiones.")


# ══════════════════════════════════════════════════════════════════════════════

def _seleccionar_sistema_pensionario(valor_sistema, vars_data):
    valor_limpio = limpiar(valor_sistema)
    if not valor_limpio:
        print("[WARN] No se recibió sistema pensionario.", file=sys.stderr)
        return
    valor_normalizado = normalizar_texto(valor_limpio)
    anio_inscripcion  = obtener_anio_fecha(vars_data["fecha_inscripcion"])
    print(f"[INFO] Sistema pensionario: {valor_limpio} | Año inscripción: {anio_inscripcion}")

    if valor_normalizado in ["ONP", "SISTEMA NACIONAL DE PENSIONES", "SNP"]:
        valor_combo = "02"
    elif valor_normalizado in ["SIN REGIMEN PENSIONARIO", "SIN RÉGIMEN PENSIONARIO"]:
        valor_combo = "99"
    else:
        if anio_inscripcion is not None and anio_inscripcion >= 2014:
            valor_combo = MAPA_SISTEMA_PENSIONES_II.get(valor_normalizado, "")
        else:
            valor_combo = MAPA_SISTEMA_PENSIONES_BASE.get(valor_normalizado, "")

    if not valor_combo:
        print(f"[WARN] Sistema pensionario no reconocido: {valor_sistema}", file=sys.stderr)
        return

    print(f"[INFO] Seleccionando SP: {valor_sistema} -> {valor_combo}")
    combo = ps.wait.until(EC.element_to_be_clickable((By.ID, "PERS_DATA_MEX_AFORE_MEX$0")))
    ps.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", combo)
    time.sleep(0.3)
    ps.driver.execute_script("arguments[0].style.border='4px solid green';", combo)
    time.sleep(0.3)
    Select(combo).select_by_value(valor_combo)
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
    """, combo, valor_combo)
    time.sleep(1)
