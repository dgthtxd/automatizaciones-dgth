"""
paso_09_compensacion.py
Módulo 9 – Compensación:
  - Chartfields (unidad, actividad, sede, referencia, línea de acción)
  - Códigos e importes de pago (filas dinámicas)
  - Calcular Compensación y aceptar modal de aviso
"""

import sys
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC

import helpers_ps as ps
from utils import limpiar


def ejecutar(vars_data):
    """
    Ejecuta el paso 9 (un solo intento, sin screenshots).
    """
    print("[INFO] Paso 9 — Compensación.")

    ps.click_tab_people_soft("ICTAB_5", "#ICPanel5", "Compensación")

    _completar_chartfields(vars_data)
    _completar_codigos_importes(vars_data)
    _calcular_compensacion()

    id_empleado    = obtener_id_empleado()
    nombre_persona = obtener_nombre_persona()

    print("[INFO] ✅ Paso 9 completado: compensación.")
    return id_empleado, nombre_persona


# ══════════════════════════════════════════════════════════════════════════════
# Helper: setear valor de un campo de forma robusta (sin exigir interactividad)
# ══════════════════════════════════════════════════════════════════════════════

def _set_valor_js(campo, valor, marcar_borde=False):
    """
    Setea el valor de un input usando JavaScript directamente.
    Evita 'invalid element state: Element is not currently interactable'
    porque NO usa .clear() ni .send_keys() (que exigen visibilidad/foco).
    Dispara addchg_win0 + eventos input/change/blur para que PeopleSoft lo registre.
    """
    ps.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", campo)
    time.sleep(0.3)
    if marcar_borde:
        try:
            ps.driver.execute_script("arguments[0].style.border='4px solid blue';", campo)
        except Exception:
            pass
    ps.driver.execute_script("""
        var el  = arguments[0];
        var val = arguments[1];
        el.value = '';
        el.value = val;
        if (typeof addchg_win0 === 'function') { try { addchg_win0(el); } catch(e){} }
        el.dispatchEvent(new Event('input',  {bubbles:true}));
        el.dispatchEvent(new Event('change', {bubbles:true}));
        el.dispatchEvent(new Event('blur',   {bubbles:true}));
    """, campo, valor)
    time.sleep(0.4)


# ══════════════════════════════════════════════════════════════════════════════
# Chartfields
# ══════════════════════════════════════════════════════════════════════════════

def _completar_chartfields(vars_data):
    print("[INFO] Haciendo click en link Chartfields.")
    ps.asegurar_frame_target()
    link_cf = ps.wait.until(EC.presence_of_element_located((By.ID, "QQ_XARTFIEL_WRK_SELECT$0")))
    ps.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", link_cf)
    time.sleep(0.5)
    ps.driver.execute_script("""
        if (typeof submitAction_win0 === 'function') {
            submitAction_win0(document.win0, 'QQ_XARTFIEL_WRK_SELECT$0');
        } else {
            document.getElementById('QQ_XARTFIEL_WRK_SELECT$0').click();
        }
    """)
    time.sleep(3)
    ps.asegurar_frame_target()

    # Unidad — entrada directa con Tab/Enter
    chartfield_unidad_limpio = limpiar(vars_data["chartfield_unidad"])
    print(f"[INFO] Chartfield Unidad: '{chartfield_unidad_limpio}' (entrada directa, sin lupa)")

    campo_unidad = ps.wait.until(EC.element_to_be_clickable((By.ID, "QQ_CHARTFIELDS_DEPTID$0")))
    ps.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", campo_unidad)
    time.sleep(0.3)
    campo_unidad.clear()
    campo_unidad.send_keys(chartfield_unidad_limpio)
    time.sleep(0.3)
    campo_unidad.send_keys(Keys.TAB)
    time.sleep(1)
    campo_unidad.send_keys(Keys.RETURN)
    time.sleep(2)
    ps.asegurar_frame_target()

    campos_post = ps.driver.find_elements(By.ID, "QQ_CHARTFIELDS_DEPTID$0")
    if campos_post:
        valor_post = campos_post[0].get_attribute("value") or ""
        if valor_post.strip():
            print(f"[INFO] ✅ Unidad aceptada por PeopleSoft: '{valor_post}'")
        else:
            print("[WARN] PeopleSoft dejó el campo Unidad vacío tras TAB+ENTER.", file=sys.stderr)

    # Resto de chartfields (entrada vía JS robusta)
    chartfields = [
        ("chartfield_actividad",     "QQ_CHARTFIELDS_PRODUCT$0",     "Actividad"),
        ("chartfield_sede",          "QQ_CHARTFIELDS_OPERATING_UNIT$0", "Sede"),
        ("chartfield_referencia",    "QQ_CHARTFIELDS_BUDGET_REF$0",  "Referencia"),
        ("chartfield_linea_accion",  "QQ_CHARTFIELDS_CHARTFIELD1$0", "Línea de Acción"),
    ]
    for clave, id_campo, etiqueta in chartfields:
        valor = limpiar(vars_data[clave])
        print(f"[INFO] Chartfield {etiqueta}: '{valor}'")
        if valor:
            campo = ps.wait.until(EC.presence_of_element_located((By.ID, id_campo)))
            _set_valor_js(campo, valor)
        else:
            print(f"[WARN] {clave} vacío.", file=sys.stderr)

    # Aceptar Chartfields
    print("[INFO] Haciendo click en Aceptar (Chartfields).")
    ps.driver.execute_script("submitAction_win0(document.win0, '#ICSave');")
    time.sleep(4)
    ps.asegurar_frame_target()
    print("[INFO] ✅ Chartfields completados.")


# ══════════════════════════════════════════════════════════════════════════════
# Códigos e importes de pago
# ══════════════════════════════════════════════════════════════════════════════

def _completar_codigos_importes(vars_data):
    codigos_lista  = [c.strip() for c in limpiar(vars_data["codigo_pago"]).split(",")  if c.strip()]
    importes_lista = [i.strip() for i in limpiar(vars_data["importe_pago"]).split(",") if i.strip()]
    n_codigos = len(codigos_lista)

    print(f"[INFO] Códigos de pago  : {codigos_lista}")
    print(f"[INFO] Importes de pago : {importes_lista}")
    print(f"[INFO] Filas a añadir   : {n_codigos - 1} (ya existe 1 por defecto)")

    # ── Añadir filas extra: (n - 1) clicks en el botón "+" (Añadir Fila) ──
    for i in range(n_codigos - 1):
        print(f"[INFO] Añadiendo fila extra {i + 1} de {n_codigos - 1}.")
        ps.asegurar_frame_target()
        ps.wait.until(EC.presence_of_element_located((By.ID, "COMPENSATION$new$0$$0")))
        ps.driver.execute_script("""
            if (typeof submitAction_win0 === 'function') {
                submitAction_win0(document.win0, 'COMPENSATION$new$0$$0');
            } else {
                document.getElementById('COMPENSATION$new$0$$0').click();
            }
        """)
        time.sleep(3)
        ps.asegurar_frame_target()

    # ── Completar TODOS los pares código/importe (fila por fila) ──
    for i in range(n_codigos):
        codigo  = codigos_lista[i]
        importe = importes_lista[i] if i < len(importes_lista) else ""

        id_codigo  = f"COMPENSATION_COMP_RATECD${i}"
        id_importe = f"COMPENSATION_COMPRATE${i}"

        # Código de pago
        print(f"[INFO] Código de pago fila {i}: {codigo}")
        ps.asegurar_frame_target()
        campo_cod = ps.wait.until(EC.presence_of_element_located((By.ID, id_codigo)))
        _set_valor_js(campo_cod, codigo, marcar_borde=True)

        # Importe
        if importe:
            print(f"[INFO] Importe fila {i}: {importe}")
            ps.asegurar_frame_target()
            campo_imp = ps.wait.until(EC.presence_of_element_located((By.ID, id_importe)))
            _set_valor_js(campo_imp, importe, marcar_borde=True)
        else:
            print(f"[WARN] No hay importe para la fila {i}.", file=sys.stderr)

    # ── Verificación final: ningún par debe quedar vacío ──
    print("[INFO] Verificando que todos los pares código/importe estén completos...")
    ps.asegurar_frame_target()
    for i in range(n_codigos):
        id_codigo  = f"COMPENSATION_COMP_RATECD${i}"
        id_importe = f"COMPENSATION_COMPRATE${i}"

        # Código
        campos_cod = ps.driver.find_elements(By.ID, id_codigo)
        if campos_cod:
            val_cod = campos_cod[0].get_attribute("value") or ""
            if val_cod.strip():
                print(f"[INFO] ✓ Código fila {i}: '{val_cod}'")
            else:
                print(f"[WARN] Código fila {i} vacío. Reintentando...", file=sys.stderr)
                _set_valor_js(campos_cod[0], codigos_lista[i])
                val_cod2 = campos_cod[0].get_attribute("value") or ""
                print(f"[INFO] ✓ Código fila {i} corregido: '{val_cod2}'"
                      if val_cod2.strip()
                      else f"[ERROR] Código fila {i} sigue vacío.", file=sys.stderr)
        else:
            print(f"[WARN] Campo {id_codigo} no encontrado.", file=sys.stderr)

        # Importe
        if i < len(importes_lista):
            campos_imp = ps.driver.find_elements(By.ID, id_importe)
            if campos_imp:
                val_imp = campos_imp[0].get_attribute("value") or ""
                if val_imp.strip():
                    print(f"[INFO] ✓ Importe fila {i}: '{val_imp}'")
                else:
                    print(f"[WARN] Importe fila {i} vacío. Reintentando...", file=sys.stderr)
                    _set_valor_js(campos_imp[0], importes_lista[i])
                    val_imp2 = campos_imp[0].get_attribute("value") or ""
                    print(f"[INFO] ✓ Importe fila {i} corregido: '{val_imp2}'"
                          if val_imp2.strip()
                          else f"[ERROR] Importe fila {i} sigue vacío.", file=sys.stderr)
            else:
                print(f"[WARN] Campo {id_importe} no encontrado.", file=sys.stderr)


# ══════════════════════════════════════════════════════════════════════════════
# Calcular Compensación
# ══════════════════════════════════════════════════════════════════════════════

def _calcular_compensacion():
    print("[INFO] Haciendo click en Calcular Compensación.")
    ps.asegurar_frame_target()

    boton_calc = ps.wait.until(EC.presence_of_element_located((
        By.ID, "DERIVED_HR_CMP_CALC_COMP_BTN$0"
    )))
    ps.driver.execute_script("arguments[0].scrollIntoView({block:'center'});", boton_calc)
    time.sleep(3)

    ps.driver.execute_script(
        "submitAction_win0(document.win0, 'DERIVED_HR_CMP_CALC_COMP_BTN$0', event);"
    )
    time.sleep(4)

    ps.aceptar_modal_aviso(
        timeout=8,
        descripcion="Aviso actualización compensación tras calcular (1000,910)"
    )

    ps.asegurar_frame_target()
    print("[INFO] ✅ Compensación calculada.")


# ══════════════════════════════════════════════════════════════════════════════
# Extraer ID de empleado
# ══════════════════════════════════════════════════════════════════════════════

def obtener_id_empleado():
    REINTENTOS  = 4
    PAUSA_SEG   = 3
    ID_ELEMENTO = "PER_ORG_ASGN_EMPLID"

    print("[INFO] Extrayendo ID de empleado (PER_ORG_ASGN_EMPLID).")
    from selenium.webdriver.support.ui import WebDriverWait

    for intento in range(1, REINTENTOS + 1):
        print(f"[INFO] Intento {intento}/{REINTENTOS} de obtener ID de empleado.")

        # Estrategia 1: frame TargetContent
        try:
            ps.driver.switch_to.default_content()
            WebDriverWait(ps.driver, 8).until(
                EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent"))
            )
            span  = WebDriverWait(ps.driver, 8).until(
                EC.presence_of_element_located((By.ID, ID_ELEMENTO))
            )
            valor = (span.text or span.get_attribute("value") or "").strip()
            if valor:
                print(f"[INFO] ✅ ID de empleado (TargetContent): {valor}")
                return valor
        except Exception as e:
            print(f"[INFO] Estrategia 1 falló (intento {intento}): {e}", file=sys.stderr)

        # Estrategia 2: default_content
        try:
            ps.driver.switch_to.default_content()
            span  = WebDriverWait(ps.driver, 5).until(
                EC.presence_of_element_located((By.ID, ID_ELEMENTO))
            )
            valor = (span.text or span.get_attribute("value") or "").strip()
            if valor:
                print(f"[INFO] ✅ ID de empleado (default_content): {valor}")
                return valor
        except Exception:
            pass

        # Estrategia 3: JavaScript en todos los iframes
        try:
            ps.driver.switch_to.default_content()
            valor = ps.driver.execute_script("""
                var id = arguments[0];
                var el = document.getElementById(id);
                if (el && el.textContent.trim()) return el.textContent.trim();
                var frames = document.querySelectorAll('iframe');
                for (var i = 0; i < frames.length; i++) {
                    try {
                        var doc = frames[i].contentDocument || frames[i].contentWindow.document;
                        var el2 = doc.getElementById(id);
                        if (el2 && el2.textContent.trim()) return el2.textContent.trim();
                    } catch(e) {}
                }
                return '';
            """, ID_ELEMENTO)
            if valor and valor.strip():
                print(f"[INFO] ✅ ID de empleado (JavaScript): {valor.strip()}")
                return valor.strip()
        except Exception as e:
            print(f"[INFO] Estrategia 3 falló (intento {intento}): {e}", file=sys.stderr)

        if intento < REINTENTOS:
            time.sleep(PAUSA_SEG)

    print("[WARN] No se pudo obtener el ID de empleado.", file=sys.stderr)
    return ""


# ══════════════════════════════════════════════════════════════════════════════
# Extraer nombre completo de la persona
# ══════════════════════════════════════════════════════════════════════════════

def obtener_nombre_persona():
    ID_ELEMENTO = "DERIVED_NAME_DISPLAY_NAME"
    print("[INFO] Extrayendo nombre de la persona (DERIVED_NAME_DISPLAY_NAME).")
    from selenium.webdriver.support.ui import WebDriverWait

    # Estrategia 1: frame TargetContent
    try:
        ps.driver.switch_to.default_content()
        WebDriverWait(ps.driver, 8).until(
            EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent"))
        )
        span  = WebDriverWait(ps.driver, 8).until(
            EC.presence_of_element_located((By.ID, ID_ELEMENTO))
        )
        valor = (span.text or span.get_attribute("textContent") or "").strip()
        if valor:
            print(f"[INFO] ✅ Nombre (TargetContent): {valor}")
            return valor
    except Exception as e:
        print(f"[INFO] Estrategia 1 nombre falló: {e}", file=sys.stderr)

    # Estrategia 2: JavaScript en todos los iframes
    try:
        ps.driver.switch_to.default_content()
        valor = ps.driver.execute_script("""
            var id = arguments[0];
            var el = document.getElementById(id);
            if (el && el.textContent.trim()) return el.textContent.trim();
            var frames = document.querySelectorAll('iframe');
            for (var i = 0; i < frames.length; i++) {
                try {
                    var doc = frames[i].contentDocument || frames[i].contentWindow.document;
                    var el2 = doc.getElementById(id);
                    if (el2 && el2.textContent.trim()) return el2.textContent.trim();
                } catch(e) {}
            }
            return '';
        """, ID_ELEMENTO)
        if valor and valor.strip():
            print(f"[INFO] ✅ Nombre (JavaScript): {valor.strip()}")
            return valor.strip()
    except Exception as e:
        print(f"[INFO] Estrategia 2 nombre falló: {e}", file=sys.stderr)

    print("[WARN] No se pudo obtener el nombre de la persona.", file=sys.stderr)
    return ""