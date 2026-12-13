"""
helpers_ps.py
Funciones reutilizables de bajo nivel para interactuar con formularios
PeopleSoft (iframes, campos de texto, combos, botones, checkboxes, modales).
"""

import sys
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC

from utils import limpiar, normalizar_texto


# ── Referencia global al driver (se inyecta desde main.py) ───────────────────
driver = None
wait   = None


def init(d, w):
    """Inyecta el driver y wait globales."""
    global driver, wait
    driver = d
    wait   = w


# ══════════════════════════════════════════════════════════════════════════════
# GESTIÓN DE FRAMES
# ══════════════════════════════════════════════════════════════════════════════
def asegurar_frame_target():
    driver.switch_to.default_content()
    wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))


# ══════════════════════════════════════════════════════════════════════════════
# HELPERS INTERNOS (JS, inmunes a stale / no-interactable)
# ══════════════════════════════════════════════════════════════════════════════
def _resaltar(id_elemento, color, scroll=True):
    """Adorno cosmético tolerante a fallo (no debe tumbar el proceso)."""
    try:
        driver.execute_script("""
            var el = document.getElementById(arguments[0]);
            if (el) {
                if (arguments[2]) el.scrollIntoView({block:'center'});
                el.style.border = '4px solid ' + arguments[1];
            }
        """, id_elemento, color, scroll)
    except Exception:
        pass


def _set_valor_js_por_id(id_campo, valor):
    """
    Setea el valor de un input por ID usando JavaScript.
    Evita InvalidElementStateException (no usa .clear()/.send_keys()).
    Dispara addchg_win0 + eventos input/change/blur.
    """
    driver.execute_script("""
        var el  = document.getElementById(arguments[0]);
        var val = arguments[1];
        if (!el) return;
        el.scrollIntoView({block:'center'});
        el.value = '';
        el.value = val;
        if (typeof addchg_win0 === 'function') { try { addchg_win0(el); } catch(e){} }
        el.dispatchEvent(new Event('input',  {bubbles:true}));
        el.dispatchEvent(new Event('change', {bubbles:true}));
        el.dispatchEvent(new Event('blur',   {bubbles:true}));
    """, id_campo, valor)


# ══════════════════════════════════════════════════════════════════════════════
# CAMPOS DE TEXTO
# ══════════════════════════════════════════════════════════════════════════════
def escribir_campo_people_soft(id_campo, valor):
    """
    Intenta send_keys; si el elemento no es interactable o está stale,
    cae a setear el valor por JavaScript.
    """
    wait.until(EC.presence_of_element_located((By.ID, id_campo)))
    _resaltar(id_campo, "blue")
    time.sleep(0.3)
    try:
        campo = driver.find_element(By.ID, id_campo)
        campo.clear()
        campo.send_keys(valor)
        driver.execute_script("""
            arguments[0].dispatchEvent(new Event('input',  {bubbles:true}));
            arguments[0].dispatchEvent(new Event('change', {bubbles:true}));
            arguments[0].dispatchEvent(new Event('blur',   {bubbles:true}));
        """, campo)
    except Exception as e:
        print(f"[INFO] send_keys falló en {id_campo} ({e}). Usando JS.", file=sys.stderr)
        _set_valor_js_por_id(id_campo, valor)
    time.sleep(0.5)


def escribir_campo_people_soft_robusto(id_campo, valor, descripcion=""):
    valor_limpio = limpiar(valor)
    if not valor_limpio:
        print(f"[INFO] Campo vacío. No se completa {descripcion} ({id_campo}).")
        return
    print(f"[INFO] Escribiendo {descripcion}: {valor_limpio}")
    asegurar_frame_target()
    wait.until(EC.presence_of_element_located((By.ID, id_campo)))
    _resaltar(id_campo, "blue")
    time.sleep(0.3)
    try:
        campo = driver.find_element(By.ID, id_campo)
        campo.clear()
        campo.send_keys(valor_limpio)
        driver.execute_script("""
            var campo = arguments[0];
            if (typeof addchg_win0 === 'function') addchg_win0(campo);
            campo.dispatchEvent(new Event('input',  {bubbles:true}));
            campo.dispatchEvent(new Event('change', {bubbles:true}));
            campo.dispatchEvent(new Event('blur',   {bubbles:true}));
        """, campo)
    except Exception as e:
        print(f"[INFO] send_keys falló en {id_campo} ({e}). Usando JS.", file=sys.stderr)
        _set_valor_js_por_id(id_campo, valor_limpio)
    time.sleep(0.8)


def escribir_si_tiene_valor(id_campo, valor, descripcion=""):
    valor_limpio = limpiar(valor)
    if not valor_limpio:
        print(f"[INFO] Campo vacío. No se completa: {descripcion} ({id_campo})")
        return
    print(f"[INFO] Completando {descripcion}: {valor_limpio}")
    if not driver.find_elements(By.ID, id_campo):
        print(f"[WARN] Campo {id_campo} no existe. Se omite {descripcion}.", file=sys.stderr)
        return
    _resaltar(id_campo, "blue")
    time.sleep(0.3)
    try:
        campo = driver.find_element(By.ID, id_campo)
        campo.clear()
        campo.send_keys(valor_limpio)
        driver.execute_script("""
            arguments[0].dispatchEvent(new Event('input',  {bubbles:true}));
            arguments[0].dispatchEvent(new Event('change', {bubbles:true}));
            arguments[0].dispatchEvent(new Event('blur',   {bubbles:true}));
            if (typeof addchg_win0 === 'function') addchg_win0(arguments[0]);
        """, campo)
    except Exception as e:
        print(f"[INFO] send_keys falló en {id_campo} ({e}). Usando JS.", file=sys.stderr)
        _set_valor_js_por_id(id_campo, valor_limpio)
    time.sleep(0.5)


def limpiar_campo_people_soft(id_campo, descripcion=""):
    print(f"[INFO] Limpiando campo {descripcion}: {id_campo}")
    asegurar_frame_target()
    if not driver.find_elements(By.ID, id_campo):
        print(f"[WARN] Campo {id_campo} no existe. Se omite limpieza.", file=sys.stderr)
        return
    _resaltar(id_campo, "blue")
    time.sleep(0.3)
    try:
        campo = driver.find_element(By.ID, id_campo)
        campo.clear()
        driver.execute_script("""
            if (typeof addchg_win0 === 'function') addchg_win0(arguments[0]);
            arguments[0].dispatchEvent(new Event('input',  {bubbles:true}));
            arguments[0].dispatchEvent(new Event('change', {bubbles:true}));
            arguments[0].dispatchEvent(new Event('blur',   {bubbles:true}));
        """, campo)
    except Exception as e:
        print(f"[INFO] clear() falló en {id_campo} ({e}). Usando JS.", file=sys.stderr)
        _set_valor_js_por_id(id_campo, "")
    time.sleep(0.5)


# ══════════════════════════════════════════════════════════════════════════════
# COMBOS / SELECTS
# ══════════════════════════════════════════════════════════════════════════════
def _seleccionar_combo_js_por_id(id_combo, valor):
    """Selecciona un valor en un combo por ID vía JS (inmune a stale)."""
    driver.execute_script("""
        var combo = document.getElementById(arguments[0]); var valor = arguments[1];
        if (!combo) return;
        combo.value = valor;
        for (var i = 0; i < combo.options.length; i++) {
            combo.options[i].selected = (combo.options[i].value === valor);
        }
        if (typeof addchg_win0 === 'function') addchg_win0(combo);
        try { if (typeof doEdits_win0==='function') doEdits_win0(combo,'','N','N','N','N','Y','Y',0); } catch(e){}
        combo.dispatchEvent(new Event('input',  {bubbles:true}));
        combo.dispatchEvent(new Event('change', {bubbles:true}));
        combo.dispatchEvent(new Event('blur',   {bubbles:true}));
    """, id_combo, valor)


def seleccionar_combo_people_soft_por_value(id_combo, valor, descripcion=""):
    print(f"[INFO] Seleccionando combo {descripcion}: {valor}")
    wait.until(EC.presence_of_element_located((By.ID, id_combo)))
    _resaltar(id_combo, "green")
    time.sleep(0.3)
    try:
        combo = driver.find_element(By.ID, id_combo)
        Select(combo).select_by_value(valor)
        # ← FIX: addchg_win0 ahora presente en el camino feliz
        driver.execute_script("""
            var combo = arguments[0];
            var valor = arguments[1];
            combo.value = valor;
            if (typeof addchg_win0 === 'function') {
                try { addchg_win0(combo); } catch(e) {}
            }
            combo.dispatchEvent(new Event('input',  {bubbles:true}));
            combo.dispatchEvent(new Event('change', {bubbles:true}));
            combo.dispatchEvent(new Event('blur',   {bubbles:true}));
        """, combo, valor)
    except Exception as e:
        print(f"[INFO] Select falló en {id_combo} ({e}). Usando JS.", file=sys.stderr)
        _seleccionar_combo_js_por_id(id_combo, valor)
    time.sleep(0.5)


def seleccionar_combo_people_soft_por_texto(id_combo, texto_visible, descripcion=""):
    print(f"[INFO] Seleccionando combo {descripcion}: {texto_visible}")
    wait.until(EC.presence_of_element_located((By.ID, id_combo)))
    _resaltar(id_combo, "green")
    time.sleep(0.3)
    try:
        Select(driver.find_element(By.ID, id_combo)).select_by_visible_text(texto_visible)
        driver.execute_script("""
            arguments[0].dispatchEvent(new Event('input',  {bubbles:true}));
            arguments[0].dispatchEvent(new Event('change', {bubbles:true}));
            arguments[0].dispatchEvent(new Event('blur',   {bubbles:true}));
        """, driver.find_element(By.ID, id_combo))
    except Exception as e:
        print(f"[WARN] No se pudo seleccionar por texto en {id_combo}: {e}", file=sys.stderr)
    time.sleep(0.5)


def seleccionar_combo_people_soft_robusto(id_combo, valor, descripcion=""):
    """Combo con doble intento (nativo + JS) y callbacks de PeopleSoft."""
    valor_limpio = limpiar(valor)
    if not valor_limpio:
        print(f"[INFO] No se recibió valor para combo {descripcion} ({id_combo}).")
        return
    print(f"[INFO] Seleccionando combo {descripcion}: {valor_limpio}")
    asegurar_frame_target()
    wait.until(EC.presence_of_element_located((By.ID, id_combo)))
    _resaltar(id_combo, "green")
    time.sleep(0.3)
    try:
        Select(driver.find_element(By.ID, id_combo)).select_by_value(valor_limpio)
    except Exception as e:
        print(f"[WARN] Select normal falló para {id_combo}: {e}", file=sys.stderr)
    _seleccionar_combo_js_por_id(id_combo, valor_limpio)
    time.sleep(1)
    asegurar_frame_target()


def seleccionar_combo_si_tiene_valor(id_combo, valor, mapa, descripcion=""):
    valor_limpio = limpiar(valor)
    if not valor_limpio:
        print(f"[INFO] Combo vacío. No se selecciona: {descripcion} ({id_combo})")
        return
    valor_normalizado = normalizar_texto(valor_limpio)
    valor_combo = mapa.get(valor_normalizado, "")
    if not valor_combo:
        print(f"[WARN] Valor no reconocido para {descripcion}: {valor}", file=sys.stderr)
        return
    print(f"[INFO] Seleccionando {descripcion}: {valor} -> {valor_combo}")
    if not driver.find_elements(By.ID, id_combo):
        print(f"[WARN] Combo {id_combo} no existe. Se omite {descripcion}.", file=sys.stderr)
        return
    _resaltar(id_combo, "green")
    time.sleep(0.3)
    try:
        Select(driver.find_element(By.ID, id_combo)).select_by_value(valor_combo)
        driver.execute_script("""
            if (typeof addchg_win0 === 'function') addchg_win0(arguments[0]);
            arguments[0].dispatchEvent(new Event('input',  {bubbles:true}));
            arguments[0].dispatchEvent(new Event('change', {bubbles:true}));
            arguments[0].dispatchEvent(new Event('blur',   {bubbles:true}));
        """, driver.find_element(By.ID, id_combo))
    except Exception as e:
        print(f"[INFO] Select falló en {id_combo} ({e}). Usando JS.", file=sys.stderr)
        _seleccionar_combo_js_por_id(id_combo, valor_combo)
    time.sleep(0.5)


# ══════════════════════════════════════════════════════════════════════════════
# BOTONES Y LINKS
# ══════════════════════════════════════════════════════════════════════════════
def click_boton_peoplesoft(id_boton, descripcion=""):
    print(f"[INFO] Haciendo click en botón: {descripcion} ({id_boton})")
    wait.until(EC.presence_of_element_located((By.ID, id_boton)))
    _resaltar(id_boton, "red")
    time.sleep(0.5)
    driver.execute_script("""
        var idBoton = arguments[0];
        var btn = document.getElementById(idBoton);
        if (btn) {
            btn.focus();
            var evt = new MouseEvent('click', {bubbles:true, cancelable:true, view:window});
            if (typeof submitAction_win0 === 'function') {
                submitAction_win0(document.win0, idBoton, evt);
            } else {
                btn.click();
            }
        }
    """, id_boton)
    time.sleep(2)


def click_boton_people_soft_robusto(id_boton, descripcion=""):
    print(f"[INFO] Haciendo click en botón: {descripcion} ({id_boton})")
    asegurar_frame_target()
    wait.until(EC.presence_of_element_located((By.ID, id_boton)))
    _resaltar(id_boton, "red")
    time.sleep(0.5)
    driver.execute_script("""
        var idBoton = arguments[0];
        var btn = document.getElementById(idBoton);
        if (btn) {
            btn.focus();
            var evt = new MouseEvent('click', {bubbles:true, cancelable:true, view:window});
            if (typeof submitAction_win0 === 'function') {
                submitAction_win0(document.win0, idBoton, evt);
            } else {
                btn.click();
            }
        }
    """, id_boton)
    time.sleep(3)
    asegurar_frame_target()


def click_link_peoplesoft(id_link, descripcion=""):
    print(f"[INFO] Haciendo click en link PeopleSoft: {descripcion} ({id_link})")
    driver.switch_to.default_content()
    wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))
    wait.until(EC.presence_of_element_located((By.ID, id_link)))
    _resaltar(id_link, "red")
    time.sleep(0.5)
    driver.execute_script("""
        var idLink = arguments[0];
        var link = document.getElementById(idLink);
        if (link) {
            link.focus();
            if (typeof submitAction_win0 === 'function') {
                submitAction_win0(document.win0, idLink);
            } else {
                link.click();
            }
        }
    """, id_link)
    time.sleep(3)


def click_tab_people_soft(id_tab, panel, descripcion=""):
    print(f"[INFO] Navegando a pestaña: {descripcion} ({id_tab} -> {panel})")
    asegurar_frame_target()

    if driver.find_elements(By.ID, id_tab):
        print(f"[INFO] Tab encontrado por ID: {id_tab}")
        _resaltar(id_tab, "orange")
        time.sleep(0.5)
    else:
        print(f"[WARN] Tab {id_tab} no encontrado por ID. Se intentará por onclick.", file=sys.stderr)

    driver.execute_script("""
        var panel = arguments[0];
        var idTab = arguments[1];
        if (typeof submitAction_win0 === 'function') {
            submitAction_win0(document.win0, panel);
        } else {
            var tab = document.getElementById(idTab);
            if (tab) {
                tab.click();
            } else {
                var links = document.getElementsByTagName('a');
                for (var i = 0; i < links.length; i++) {
                    var oc = links[i].getAttribute('onclick') || '';
                    if (oc.indexOf(panel) !== -1) { links[i].click(); break; }
                }
            }
        }
    """, panel, id_tab)
    time.sleep(4)
    asegurar_frame_target()
    print(f"[INFO] Navegado a pestaña: {descripcion}")


# ══════════════════════════════════════════════════════════════════════════════
# CHECKBOXES
# ══════════════════════════════════════════════════════════════════════════════
def set_checkbox_people_soft(id_checkbox, marcar=True, descripcion=""):
    accion = "Marcando" if marcar else "Desmarcando"
    print(f"[INFO] {accion} checkbox: {descripcion} ({id_checkbox})")
    asegurar_frame_target()
    wait.until(EC.presence_of_element_located((By.ID, id_checkbox)))
    _resaltar(id_checkbox, "purple")
    time.sleep(0.5)
    try:
        checkbox = driver.find_element(By.ID, id_checkbox)
        if checkbox.is_selected() == marcar:
            print(f"[INFO] Checkbox '{descripcion}' ya estaba en el estado correcto.")
            return
    except Exception:
        pass
    driver.execute_script("""
        var chk = document.getElementById(arguments[0]);
        if (chk && chk.checked !== arguments[1]) {
            chk.focus();
            chk.click();
        }
    """, id_checkbox, marcar)
    time.sleep(3)
    asegurar_frame_target()


# ══════════════════════════════════════════════════════════════════════════════
# MODALES
# ══════════════════════════════════════════════════════════════════════════════
def aceptar_mensaje_peoplesoft_si_aparece(timeout=8):
    print("[INFO] Verificando si aparece mensaje modal.")
    try:
        driver.switch_to.default_content()
        wait_modal = WebDriverWait(driver, timeout)
        wait_modal.until(EC.presence_of_element_located((By.ID, "#ICOK")))
        _resaltar("#ICOK", "red", scroll=True)
        time.sleep(0.3)
        print("[INFO] Modal detectado. Haciendo click en Aceptar.")
        driver.execute_script("""
            var btn = document.getElementById('#ICOK');
            if (btn) {
                btn.focus();
                if (typeof oParentWin !== 'undefined' && oParentWin &&
                    typeof oParentWin.submitAction_win0 === 'function') {
                    oParentWin.submitAction_win0(oParentWin.document.win0, '#ICOK');
                } else if (typeof submitAction_win0 === 'function') {
                    submitAction_win0(document.win0, '#ICOK');
                } else {
                    btn.click();
                }
            }
        """)
        time.sleep(4)
        driver.switch_to.default_content()
        wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))
        print("[INFO] Modal aceptado.")
        return True
    except Exception as e:
        print(f"[INFO] No apareció modal o ya desapareció: {e}")
        try:
            driver.switch_to.default_content()
            wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))
        except Exception:
            pass
        return False


def aceptar_modal_aviso(timeout=8, descripcion=""):
    print(f"[INFO] Verificando modal de aviso: {descripcion}")
    try:
        driver.switch_to.default_content()
        wait_modal = WebDriverWait(driver, timeout)
        boton_ok = wait_modal.until(EC.element_to_be_clickable((
            By.XPATH,
            "//input[@type='button' and @value='Aceptar' and @name='#ICOK']"
        )))
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", boton_ok)
        time.sleep(0.5)
        driver.execute_script("arguments[0].style.border='4px solid red';", boton_ok)
        time.sleep(0.5)
        print(f"[INFO] Modal detectado: '{descripcion}'. Haciendo click en Aceptar.")
        boton_ok.click()
        time.sleep(4)
        print(f"[INFO] ✓ Modal '{descripcion}' aceptado.")
        return True
    except Exception as e:
        print(f"[INFO] No apareció modal: '{descripcion}'. {e}")
        return False
    finally:
        try:
            driver.switch_to.default_content()
            wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))
        except Exception:
            pass