import sys
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC

from config import MAPA_TIPO_CUENTA, MAPA_BANCOS
from helpers import normalizar_texto, parsear_fecha_efectiva
from browser import (
    switch_target, switch_frame,
    aceptar_alerta_si_existe, esperar_loader,
    disparar_eventos_campo, escribir_campo_id,
    click_boton_id, guardar_cambios, buscar_textbox_por_label,
)


def seleccionar_tipo_cuenta(driver, wait, tipo_cuenta):
    if not tipo_cuenta:
        print("[WARN] No se recibió tipo_cuenta. Se omite combo.", file=sys.stderr)
        return

    tipo_norm = normalizar_texto(tipo_cuenta)
    valor = MAPA_TIPO_CUENTA.get(tipo_norm, "")

    if not valor:
        raise Exception(f"Tipo de cuenta no reconocido: {tipo_cuenta}")

    print(f"[INFO] Tipo cuenta: {tipo_cuenta} -> {valor}")

    combo = wait.until(EC.element_to_be_clickable((By.ID, "PYE_BANKACCT_ACCOUNT_TYPE_PYE$0")))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", combo)
    time.sleep(0.4)
    driver.execute_script("arguments[0].style.border='4px solid green';", combo)
    time.sleep(0.4)

    try:
        Select(combo).select_by_value(valor)
    except Exception as e:
        print(f"[WARN] Select normal falló: {e}", file=sys.stderr)

    driver.execute_script("""
        var combo = arguments[0]; var valor = arguments[1];
        combo.value = valor;
        for (var i = 0; i < combo.options.length; i++) {
            combo.options[i].selected = (combo.options[i].value === valor);
        }
        if (typeof addchg_win0 === 'function') { addchg_win0(combo); }
        combo.dispatchEvent(new Event('input',  {bubbles:true}));
        combo.dispatchEvent(new Event('change', {bubbles:true}));
        combo.dispatchEvent(new Event('blur',   {bubbles:true}));
        if (typeof submitAction_win0 === 'function') { submitAction_win0(combo.form, combo.id); }
    """, combo, valor)

    time.sleep(4)
    switch_target(driver, wait)


def resolver_codigo_banco(banco):
    banco_norm = normalizar_texto(banco)
    codigo = MAPA_BANCOS.get(banco_norm, "")

    if not codigo:
        raise Exception(f"Banco no reconocido: {banco}")

    print(f"[INFO] Banco: {banco} -> {codigo}")
    return codigo


def click_lupa_banco(driver, wait):
    print("[INFO] Haciendo click en lupa de Banco.")

    switch_target(driver, wait)

    lupa = wait.until(EC.element_to_be_clickable((By.ID, "PYE_BANKACCT_BANK_CD$prompt$0")))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", lupa)
    time.sleep(0.4)
    driver.execute_script("arguments[0].style.border='4px solid orange';", lupa)
    time.sleep(0.4)

    try:
        lupa.click()
    except Exception as e:
        print(f"[WARN] Click normal en lupa falló: {e}", file=sys.stderr)
        driver.execute_script("""
            var link = document.getElementById('PYE_BANKACCT_BANK_CD$prompt$0');
            if (link) {
                link.focus();
                if (typeof pAction_win0 === 'function') {
                    pAction_win0(document.win0, 'PYE_BANKACCT_BANK_CD$prompt$0');
                } else { link.click(); }
            }
        """)

    time.sleep(4)
    print("[INFO] Lupa de Banco abierta.")


def escribir_banco_en_ptmodframe_0(driver, codigo_banco):
    print(f"[INFO] Escribiendo ID Banco en ptModFrame_0: {codigo_banco}")

    switch_frame(driver, "ptModFrame_0", timeout=25)

    campo = WebDriverWait(driver, 25).until(
        EC.element_to_be_clickable((By.ID, "BANK_EC_TBL_BANK_CD"))
    )

    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", campo)
    time.sleep(0.5)
    driver.execute_script("arguments[0].style.border='4px solid blue';", campo)
    time.sleep(0.5)

    campo.clear()
    campo.send_keys(codigo_banco)
    disparar_eventos_campo(driver, campo)

    time.sleep(1)
    print("[INFO] ✅ Código de banco escrito en ptModFrame_0.")


def click_consultar_banco(driver):
    print("[INFO] Haciendo click en Consultar del prompt.")

    frames_a_probar = ["ptModFrame_0", "ptModFrame_1"]

    for frame_name in frames_a_probar:
        try:
            switch_frame(driver, frame_name, timeout=10)

            boton = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.ID, "#ICSearch"))
            )

            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", boton)
            time.sleep(0.5)
            driver.execute_script("arguments[0].style.border='4px solid red';", boton)
            time.sleep(0.5)

            try:
                boton.click()
            except Exception as e:
                print(f"[WARN] Click normal en Consultar falló: {e}", file=sys.stderr)
                driver.execute_script("""
                    var btn = document.getElementById('#ICSearch');
                    if (btn) {
                        btn.focus();
                        if (typeof submitAction_win0 === 'function') {
                            submitAction_win0(document.win0, '#ICSearch');
                        } else { btn.click(); }
                    }
                """)

            time.sleep(4)
            print(f"[INFO] ✅ Consultar ejecutado en {frame_name}.")
            return

        except Exception as e:
            print(f"[INFO] Frame {frame_name} no disponible, probando siguiente.", file=sys.stderr)

    raise Exception("No se pudo hacer click en Consultar en ningún frame del modal.")


def seleccionar_resultado_banco(driver, wait, codigo_banco):
    print(f"[INFO] Seleccionando resultado de banco: {codigo_banco}")

    for frame_name in ["ptModFrame_0", "ptModFrame_1"]:
        try:
            switch_frame(driver, frame_name, timeout=15)

            try:
                resultado = WebDriverWait(driver, 15).until(
                    EC.element_to_be_clickable((By.LINK_TEXT, codigo_banco))
                )
                print(f"[INFO] Resultado encontrado por LINK_TEXT en {frame_name}: {codigo_banco}")
            except Exception:
                print(
                    f"[WARN] No encontró por LINK_TEXT en {frame_name}. Intentando SEARCH_RESULT1.",
                    file=sys.stderr
                )
                resultado = WebDriverWait(driver, 15).until(
                    EC.element_to_be_clickable((By.ID, "SEARCH_RESULT1"))
                )

            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", resultado)
            time.sleep(0.5)
            driver.execute_script("arguments[0].style.border='4px solid green';", resultado)
            time.sleep(0.5)

            try:
                resultado.click()
            except Exception as e:
                print(f"[WARN] Click normal en resultado falló: {e}", file=sys.stderr)
                driver.execute_script("""
                    var res = arguments[0];
                    if (typeof doUpdateParent === 'function') {
                        doUpdateParent(document.win0, '#ICRow0');
                    } else { res.click(); }
                """, resultado)

            time.sleep(4)
            switch_target(driver, wait)
            print("[INFO] ✅ Banco seleccionado y se volvió a TargetContent.")
            return

        except Exception as e:
            print(f"[INFO] Frame {frame_name} no disponible, probando siguiente: {e}", file=sys.stderr)

    raise Exception(f"No se pudo seleccionar el banco {codigo_banco}.")


def escribir_numero_cuenta(driver, wait, cuenta):
    if not cuenta:
        raise Exception("No se recibió cuenta en el JSON.")

    print(f"[INFO] Escribiendo Número Cuenta: {cuenta}")

    switch_target(driver, wait)

    campo = buscar_textbox_por_label(driver, "Número Cuenta")
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", campo)
    time.sleep(0.4)
    driver.execute_script("arguments[0].style.border='4px solid blue';", campo)
    time.sleep(0.4)

    campo.clear()
    campo.send_keys(cuenta)
    disparar_eventos_campo(driver, campo)
    time.sleep(1)

    valor_actual = campo.get_attribute("value") or ""
    print(f"[INFO] Valor actual Número Cuenta: {valor_actual}")

    if valor_actual.strip() == cuenta:
        print("[INFO] ✅ Número Cuenta colocado correctamente.")
    else:
        print(
            f"[WARN] Número Cuenta no quedó como se esperaba. "
            f"Esperado: {cuenta}, Actual: {valor_actual}",
            file=sys.stderr
        )


def escribir_nombre_cuenta(driver, wait, nombre_empleado):
    if not nombre_empleado:
        raise Exception("No se recibió nombre_empleado en el JSON.")

    print(f"[INFO] Escribiendo Nombre Cuenta: {nombre_empleado}")

    switch_target(driver, wait)

    campo = wait.until(EC.element_to_be_clickable((By.ID, "PYE_BANKACCT_ACCOUNT_NAME$0")))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", campo)
    time.sleep(0.4)
    driver.execute_script("arguments[0].style.border='4px solid blue';", campo)
    time.sleep(0.4)

    campo.clear()
    campo.send_keys(nombre_empleado)
    disparar_eventos_campo(driver, campo)
    time.sleep(1)

    valor_actual = campo.get_attribute("value") or ""
    print(f"[INFO] Valor actual Nombre Cuenta: {valor_actual}")

    if valor_actual.strip() == nombre_empleado:
        print("[INFO] ✅ Nombre Cuenta colocado correctamente.")
    else:
        print(
            f"[WARN] Nombre Cuenta no quedó como se esperaba. "
            f"Esperado: {nombre_empleado}, Actual: {valor_actual}",
            file=sys.stderr
        )


def ir_especific_elecciones_pago_neto(driver, wait):
    print("[INFO] Ingresando a Especif Elecciones Pago Neto.")

    switch_target(driver, wait)
    esperar_loader(driver)

    link = wait.until(EC.element_to_be_clickable((By.ID, "DERIVED_GP_NET_PAY_ELECT_LBL")))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", link)
    time.sleep(0.4)
    driver.execute_script("arguments[0].style.border='4px solid purple';", link)
    time.sleep(0.4)

    try:
        link.click()
    except Exception as e:
        print(f"[WARN] Click normal en Especif Elecciones Pago Neto falló: {e}", file=sys.stderr)
        driver.execute_script("""
            if (typeof submitAction_win0 === 'function') {
                submitAction_win0(document.win0, 'DERIVED_GP_NET_PAY_ELECT_LBL');
            } else { arguments[0].click(); }
        """, link)

    time.sleep(5)
    aceptar_alerta_si_existe(driver)
    switch_target(driver, wait)

    wait.until(EC.presence_of_element_located((By.ID, "GP_NET_DIST_RUN_TYPE$0")))
    print("[INFO] ✅ Pantalla Especif Elecciones Pago Neto cargada.")


def escribir_tipo_proceso_nomina(driver, wait):
    print("[INFO] Escribiendo GP_NET_DIST_RUN_TYPE$0 = TE_NOM")

    switch_target(driver, wait)
    esperar_loader(driver)

    campo = wait.until(EC.element_to_be_clickable((By.ID, "GP_NET_DIST_RUN_TYPE$0")))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", campo)
    time.sleep(0.4)
    driver.execute_script("arguments[0].style.border='4px solid blue';", campo)
    time.sleep(0.4)

    campo.clear()
    campo.send_keys("TE_NOM")
    disparar_eventos_campo(driver, campo)
    time.sleep(1)

    print(f"[INFO] Valor actual Tipo Proceso: {campo.get_attribute('value') or ''}")
    print("[INFO] ✅ Tipo proceso TE_NOM colocado.")


def escribir_fecha_efectiva_pago_neto(driver, wait, fecha_efectiva):
    fecha_formateada = parsear_fecha_efectiva(fecha_efectiva)

    print(f"[INFO] Escribiendo Fecha Efectiva: {fecha_formateada}")

    switch_target(driver, wait)
    esperar_loader(driver)

    campo = wait.until(EC.element_to_be_clickable((By.ID, "GP_NET_DIST_DT_EFFDT$0")))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", campo)
    time.sleep(0.4)
    driver.execute_script("arguments[0].style.border='4px solid blue';", campo)
    time.sleep(0.4)

    campo.clear()
    campo.send_keys(fecha_formateada)
    disparar_eventos_campo(driver, campo)
    time.sleep(1)

    valor_actual = campo.get_attribute("value") or ""
    print(f"[INFO] Valor actual Fecha Efectiva: {valor_actual}")

    if valor_actual.strip() == fecha_formateada:
        print("[INFO] ✅ Fecha Efectiva colocada correctamente.")
    else:
        print(
            f"[WARN] Fecha Efectiva no quedó como se esperaba. "
            f"Esperado: {fecha_formateada}, Actual: {valor_actual}",
            file=sys.stderr
        )


def seleccionar_metodo_pago_transferencia(driver, wait):
    print("[INFO] Seleccionando Método de Pago: Transferencia")

    switch_target(driver, wait)
    esperar_loader(driver)

    combo = wait.until(EC.element_to_be_clickable((By.ID, "GP_NET_DIST_DTL_PAYMENT_MTHD$0")))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", combo)
    time.sleep(0.4)
    driver.execute_script("arguments[0].style.border='4px solid green';", combo)
    time.sleep(0.4)

    try:
        Select(combo).select_by_value("W")
    except Exception as e:
        print(f"[WARN] Select normal Método Pago falló: {e}", file=sys.stderr)

    driver.execute_script("""
        var combo = arguments[0]; combo.value = 'W';
        for (var i = 0; i < combo.options.length; i++) {
            combo.options[i].selected = (combo.options[i].value === 'W');
        }
        if (typeof addchg_win0 === 'function') { addchg_win0(combo); }
        combo.dispatchEvent(new Event('input',  {bubbles:true}));
        combo.dispatchEvent(new Event('change', {bubbles:true}));
        combo.dispatchEvent(new Event('blur',   {bubbles:true}));
    """, combo)

    time.sleep(2)

    valor_actual = combo.get_attribute("value") or ""
    print(f"[INFO] Valor actual Método Pago: {valor_actual}")

    if valor_actual == "W":
        print("[INFO] ✅ Método de Pago Transferencia seleccionado.")
    else:
        print(
            f"[WARN] Método Pago no quedó como se esperaba. Esperado: W, Actual: {valor_actual}",
            file=sys.stderr
        )


def escribir_account_id_pago_neto(driver, wait):
    print("[INFO] Escribiendo Account ID = 1")

    switch_target(driver, wait)
    esperar_loader(driver)

    campo = wait.until(EC.element_to_be_clickable((By.ID, "GP_NET_DIST_DTL_ACCOUNT_ID$0")))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", campo)
    time.sleep(0.4)
    driver.execute_script("arguments[0].style.border='4px solid blue';", campo)
    time.sleep(0.4)

    campo.clear()
    campo.send_keys("1")
    disparar_eventos_campo(driver, campo)
    esperar_loader(driver)  # ← reemplaza time.sleep(1), espera el AJAX real

    print(f"[INFO] Valor actual Account ID: {campo.get_attribute('value') or ''}")
    print("[INFO] ✅ Account ID colocado.")


def escribir_porcentaje_pago_neto(driver, wait, intento=""):
    etiqueta = f" ({intento})" if intento else ""
    print(f"[INFO] Escribiendo Percent Rate = 100{etiqueta}")

    switch_target(driver, wait)
    esperar_loader(driver)

    campo = wait.until(EC.element_to_be_clickable((By.ID, "GP_NET_DIST_DTL_PERCENT_RATE$0")))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", campo)
    time.sleep(0.4)
    driver.execute_script("arguments[0].style.border='4px solid blue';", campo)
    time.sleep(0.4)

    campo.clear()
    campo.send_keys("100")
    time.sleep(0.3)
    driver.execute_script("arguments[0].value = '100';", campo)

    disparar_eventos_campo(driver, campo)
    time.sleep(2)
    aceptar_alerta_si_existe(driver)

    try:
        switch_target(driver, wait)
        esperar_loader(driver)
    except Exception:
        pass

    valor_actual = ""
    try:
        campo = wait.until(
            EC.presence_of_element_located((By.ID, "GP_NET_DIST_DTL_PERCENT_RATE$0"))
        )
        valor_actual = campo.get_attribute("value") or ""
    except Exception as e:
        print(f"[WARN] No se pudo releer Percent Rate{etiqueta}: {e}", file=sys.stderr)

    print(f"[INFO] Valor actual Percent Rate{etiqueta}: {valor_actual}")

    if valor_actual.strip() == "100":
        print(f"[INFO] ✅ Percent Rate 100 colocado correctamente{etiqueta}.")
    else:
        print(
            f"[WARN] Percent Rate no quedó como se esperaba{etiqueta}. "
            f"Esperado: 100, Actual: {valor_actual}",
            file=sys.stderr
        )


def activar_checkbox_default_pago_neto(driver, wait):
    print("[INFO] Activando checkbox Default Pago Neto (Elección p/Defecto).")

    switch_target(driver, wait)
    esperar_loader(driver)

    checkbox = wait.until(EC.presence_of_element_located((By.ID, "GP_NET_DIST_DEFAULT_IND$0")))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", checkbox)
    time.sleep(0.7)
    driver.execute_script("arguments[0].style.outline='5px solid orange';", checkbox)
    time.sleep(0.7)

    marcado = driver.execute_script(
        "return document.getElementById('GP_NET_DIST_DEFAULT_IND$0').checked === true;"
    )
    print(f"[INFO] Estado inicial checkbox Default: {marcado}")

    if marcado:
        print("[INFO] Checkbox Default ya estaba activado.")
        return

    try:
        print("[INFO] Intentando click JavaScript directo en checkbox Default.")
        driver.execute_script("""
            var chk = document.getElementById('GP_NET_DIST_DEFAULT_IND$0');
            if (!chk) throw new Error('No se encontró GP_NET_DIST_DEFAULT_IND$0');
            chk.scrollIntoView({block:'center'});
            chk.focus();
            if (!chk.checked) { chk.click(); }
        """)

        time.sleep(6)
        aceptar_alerta_si_existe(driver)

        try:
            switch_target(driver, wait)
        except Exception:
            pass

    except Exception as e:
        print(f"[WARN] Click JavaScript directo en checkbox falló: {e}", file=sys.stderr)
        print("[INFO] Ejecutando fallback manual del checkbox Default.")

        switch_target(driver, wait)
        esperar_loader(driver)

        driver.execute_script("""
            var chk = document.getElementById('GP_NET_DIST_DEFAULT_IND$0');
            if (!chk) throw new Error('No se encontró GP_NET_DIST_DEFAULT_IND$0 en fallback');
            chk.scrollIntoView({block:'center'});
            chk.focus();
            chk.checked = true;
            var hidden = document.getElementsByName('GP_NET_DIST_DEFAULT_IND$chk$0')[0];
            if (hidden) { hidden.value = 'Y'; }
            if (typeof setupTimeout2 === 'function') { setupTimeout2(); }
            if (typeof addchg_win0 === 'function') { addchg_win0(chk); }
            chk.dispatchEvent(new Event('input',  {bubbles:true}));
            chk.dispatchEvent(new Event('change', {bubbles:true}));
            if (typeof submitAction_win0 === 'function') { submitAction_win0(chk.form, chk.id); }
        """)

        time.sleep(6)
        aceptar_alerta_si_existe(driver)

        try:
            switch_target(driver, wait)
        except Exception:
            pass

    try:
        switch_target(driver, wait)
        esperar_loader(driver)

        estado_final = driver.execute_script("""
            var chk = document.getElementById('GP_NET_DIST_DEFAULT_IND$0');
            return chk ? chk.checked === true : null;
        """)

        print(f"[INFO] Estado final checkbox Default: {estado_final}")

        if estado_final is True:
            print("[INFO] ✅ Checkbox Default activado correctamente.")
        else:
            print(
                "[WARN] No se pudo confirmar visualmente que el checkbox quedó activado. "
                "Puede haberse enviado el submit de PeopleSoft igualmente.",
                file=sys.stderr
            )

    except Exception as e:
        print(f"[WARN] No se pudo verificar checkbox luego del submit: {e}", file=sys.stderr)