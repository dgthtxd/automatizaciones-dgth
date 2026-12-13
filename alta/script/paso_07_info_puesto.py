"""
paso_07_info_puesto.py
Módulo 7 – Información de Puesto:
  - Click en "Nº Contrato Siguiente"
  - Expandir Sección Perú
  - Seleccionar Tipo de Ingreso
  - Gestionar checkbox Controlable
"""

import sys
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.webdriver.support import expected_conditions as EC

import helpers_ps as ps
from utils import limpiar, normalizar_texto
from mapas import MAPA_TIPO_INGRESO


def ejecutar(vars_data):
    print("[INFO] Navegando a Módulo 7 - Información de Puesto.")

    try:
        ps.click_tab_people_soft("ICTAB_1", "#ICPanel1", "Información de Puesto")
    except Exception as e:
        print(f"[WARN] No se pudo navegar a Información de Puesto: {e}", file=sys.stderr)

    # ── Paso 1: Nº Contrato Siguiente ─────────────────────────────────────────
    try:
        print("[INFO] Haciendo click en 'Nº Contrato Siguiente'.")
        ps.asegurar_frame_target()
        boton_contrato = ps.wait.until(EC.presence_of_element_located((
            By.ID, "DERIVED_HR_CONTRACT_NEXT_BTN$0"
        )))
        ps.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", boton_contrato)
        time.sleep(0.5)
        ps.driver.execute_script("arguments[0].style.border='4px solid red';", boton_contrato)
        time.sleep(0.5)
        ps.driver.execute_script("""
            var btn = document.getElementById('DERIVED_HR_CONTRACT_NEXT_BTN$0');
            if (btn) {
                btn.focus();
                if (typeof submitAction_win0 === 'function') {
                    submitAction_win0(document.win0, btn.id);
                } else {
                    btn.click();
                }
            }
        """)
        time.sleep(3)
        ps.asegurar_frame_target()
        print("[INFO] 'Nº Contrato Siguiente' completado.")
    except Exception as e:
        print(f"[WARN] No se pudo hacer click en Nº Contrato Siguiente: {e}", file=sys.stderr)

    # ── Paso 2: Expandir Sección Perú ─────────────────────────────────────────
    try:
        print("[INFO] Haciendo click en 'Expandir Sección Perú'.")
        ps.asegurar_frame_target()
        link_peru = ps.wait.until(EC.presence_of_element_located((By.ID, "DERIVED_IC_GBL_MEX$0")))
        ps.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", link_peru)
        time.sleep(0.5)
        ps.driver.execute_script("arguments[0].style.border='4px solid orange';", link_peru)
        time.sleep(0.5)

        aria_expanded = link_peru.get_attribute("aria-expanded") or "false"
        print(f"[INFO] Estado actual aria-expanded: {aria_expanded}")

        if aria_expanded.lower() != "true":
            ps.driver.execute_script("""
                var link = document.getElementById('DERIVED_IC_GBL_MEX$0');
                if (link) {
                    link.focus();
                    if (typeof submitAction_win0 === 'function') {
                        submitAction_win0(document.win0, 'DERIVED_IC_GBL_MEX$0');
                    } else {
                        link.click();
                    }
                }
            """)
            time.sleep(3)
            ps.asegurar_frame_target()
            print("[INFO] Sección Perú expandida correctamente.")
        else:
            print("[INFO] Sección Perú ya estaba expandida.")
    except Exception as e:
        print(f"[WARN] No se pudo expandir Sección Perú: {e}", file=sys.stderr)

    # ── Paso 3: Tipo de Ingreso ───────────────────────────────────────────────
    tipo_ingreso_limpio = normalizar_texto(vars_data["tipo_ingreso"])
    valor_tipo_ingreso  = MAPA_TIPO_INGRESO.get(tipo_ingreso_limpio, "")
    print(f"[INFO] Tipo ingreso: '{tipo_ingreso_limpio}' -> valor combo: '{valor_tipo_ingreso}'")

    if valor_tipo_ingreso:
        try:
            ps.asegurar_frame_target()
            combo_ti = ps.wait.until(EC.element_to_be_clickable((By.ID, "JOB_JR_WORKER_TYPE_MEX$0")))
            ps.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", combo_ti)
            time.sleep(0.4)
            ps.driver.execute_script("arguments[0].style.border='4px solid green';", combo_ti)
            time.sleep(0.3)

            try:
                Select(combo_ti).select_by_value(valor_tipo_ingreso)
            except Exception as e_sel:
                print(f"[WARN] Select nativo falló: {e_sel}", file=sys.stderr)

            ps.driver.execute_script("""
                var combo = arguments[0];
                var valor = arguments[1];
                combo.value = valor;
                for (var i = 0; i < combo.options.length; i++) {
                    combo.options[i].selected = (combo.options[i].value === valor);
                }
                if (typeof addchg_win0 === 'function') addchg_win0(combo);
                try {
                    if (typeof doEdits_win0 === 'function') {
                        doEdits_win0(combo, '', 'N', 'N', 'N', 'N', 'Y', 'Y', 0);
                    }
                } catch(e) {}
                combo.dispatchEvent(new Event('input',  {bubbles:true}));
                combo.dispatchEvent(new Event('change', {bubbles:true}));
                combo.dispatchEvent(new Event('blur',   {bubbles:true}));
            """, combo_ti, valor_tipo_ingreso)
            time.sleep(1)
            ps.asegurar_frame_target()

            combo_ti    = ps.wait.until(EC.presence_of_element_located((By.ID, "JOB_JR_WORKER_TYPE_MEX$0")))
            valor_actual = combo_ti.get_attribute("value")
            print(f"[INFO] Valor actual Tipo Ingreso: {valor_actual}")

            if valor_actual != valor_tipo_ingreso:
                print(
                    f"[WARN] Tipo Ingreso no quedó en '{valor_tipo_ingreso}'. "
                    f"Actual: '{valor_actual}'. Reintentando.", file=sys.stderr
                )
                ps.driver.execute_script("""
                    var idCombo = arguments[0]; var valor = arguments[1];
                    var combo   = document.getElementById(idCombo);
                    if (combo) {
                        combo.value = valor;
                        for (var i = 0; i < combo.options.length; i++) {
                            combo.options[i].selected = (combo.options[i].value === valor);
                        }
                        if (typeof addchg_win0 === 'function') addchg_win0(combo);
                        combo.dispatchEvent(new Event('change', {bubbles:true}));
                    }
                """, "JOB_JR_WORKER_TYPE_MEX$0", valor_tipo_ingreso)
                time.sleep(1)
        except Exception as e:
            print(f"[WARN] No se pudo seleccionar Tipo de Ingreso: {e}", file=sys.stderr)
    else:
        print(
            f"[WARN] Tipo de ingreso no reconocido o vacío: '{vars_data['tipo_ingreso']}'. "
            "No se selecciona combo.", file=sys.stderr
        )

    # ── Paso 4: Controlable ───────────────────────────────────────────────────
    tipo_puesto_limpio = normalizar_texto(vars_data["tipo_puesto"])
    controlable_limpio = normalizar_texto(vars_data["controlable"])
    print(f"[INFO] Tipo puesto: '{tipo_puesto_limpio}' | Controlable: '{controlable_limpio}'")

    if tipo_puesto_limpio == "PRACTICANTE":
        print("[INFO] Tipo de puesto es Practicante → Controlable desmarcado.")
        _set_checkbox_controlable(False, "Practicante")
    elif controlable_limpio == "SI":
        print("[INFO] Controlable = SI → se marca el checkbox.")
        _set_checkbox_controlable(True, "Controlable SI")
    else:
        print(f"[INFO] Controlable = '{vars_data['controlable']}' → se deja desmarcado.")
        _set_checkbox_controlable(False, "Controlable NO/vacío")

    print("[INFO] ✅ Paso 7 completado: información de puesto.")


# ══════════════════════════════════════════════════════════════════════════════

def _set_checkbox_controlable(debe_marcar: bool, descripcion: str):
    try:
        ps.asegurar_frame_target()
        checkbox = ps.wait.until(EC.presence_of_element_located((By.ID, "QQ_JOBJRSUNAT_QQ_CONTROLABLE$0")))
        ps.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", checkbox)
        time.sleep(0.5)
        ps.driver.execute_script("arguments[0].style.border='4px solid purple';", checkbox)
        time.sleep(0.5)

        esta_marcado = checkbox.is_selected()
        accion = "Marcando" if debe_marcar else "Desmarcando"
        print(f"[INFO] {accion} checkbox Controlable ({descripcion}). "
              f"Estado actual: {'marcado' if esta_marcado else 'desmarcado'}")

        if esta_marcado == debe_marcar:
            print("[INFO] Checkbox Controlable ya estaba en el estado correcto.")
            return

        ps.driver.execute_script("""
            var chk = arguments[0];
            chk.focus();
            chk.click();
        """, checkbox)
        time.sleep(3)
        ps.asegurar_frame_target()

        checkbox     = ps.wait.until(EC.presence_of_element_located((By.ID, "QQ_JOBJRSUNAT_QQ_CONTROLABLE$0")))
        estado_final = checkbox.is_selected()
        print(f"[INFO] Estado final Controlable: {'marcado' if estado_final else 'desmarcado'}")

        if estado_final != debe_marcar:
            print(
                f"[WARN] Controlable no quedó en el estado deseado "
                f"({'marcado' if debe_marcar else 'desmarcado'}). Reintentando.", file=sys.stderr
            )
            ps.driver.execute_script("arguments[0].click();", checkbox)
            time.sleep(2)
            ps.asegurar_frame_target()

    except Exception as e:
        print(f"[WARN] No se pudo gestionar checkbox Controlable: {e}", file=sys.stderr)
