import sys
import time

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager


def crear_driver():
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    wait = WebDriverWait(driver, 20)
    return driver, wait


# ── Navegación de frames ──────────────────────────────────────────────────────

def switch_target(driver, wait):
    driver.switch_to.default_content()
    wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))


def switch_frame(driver, nombre, timeout=25):
    driver.switch_to.default_content()
    WebDriverWait(driver, timeout).until(
        EC.frame_to_be_available_and_switch_to_it((By.NAME, nombre))
    )
    print(f"[INFO] Dentro del frame: {nombre}")


# ── Esperas y alertas ─────────────────────────────────────────────────────────

def aceptar_alerta_si_existe(driver):
    try:
        WebDriverWait(driver, 2).until(EC.alert_is_present())
        alerta = driver.switch_to.alert
        print(f"[INFO] Alerta detectada: {alerta.text}")
        alerta.accept()
        time.sleep(2)
        print("[INFO] Alerta aceptada.")
    except Exception:
        pass


def esperar_loader(driver):
    try:
        WebDriverWait(driver, 2).until(
            lambda d: d.execute_script(
                "return typeof isLoaderInProcess === 'function' && isLoaderInProcess();"
            )
        )
    except Exception:
        pass

    try:
        WebDriverWait(driver, 20).until(
            lambda d: d.execute_script(
                "return (typeof isLoaderInProcess !== 'function') || !isLoaderInProcess();"
            )
        )
    except Exception:
        pass


# ── Interacción con elementos ─────────────────────────────────────────────────

def disparar_eventos_campo(driver, campo):
    driver.execute_script("""
        var campo = arguments[0];
        if (typeof addchg_win0 === 'function') { addchg_win0(campo); }
        campo.dispatchEvent(new Event('input',  {bubbles:true}));
        campo.dispatchEvent(new Event('change', {bubbles:true}));
        campo.dispatchEvent(new Event('blur',   {bubbles:true}));
    """, campo)


def escribir_campo_id(driver, wait, id_campo, valor, descripcion=""):
    print(f"[INFO] Escribiendo {descripcion}: {valor}")

    campo = wait.until(EC.element_to_be_clickable((By.ID, id_campo)))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", campo)
    time.sleep(0.4)
    driver.execute_script("arguments[0].style.border='4px solid blue';", campo)
    time.sleep(0.4)

    campo.clear()
    campo.send_keys(valor)
    disparar_eventos_campo(driver, campo)
    time.sleep(1)


def click_boton_id(driver, wait, id_boton, descripcion=""):
    print(f"[INFO] Click en {descripcion}: {id_boton}")

    boton = wait.until(EC.element_to_be_clickable((By.ID, id_boton)))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", boton)
    time.sleep(0.4)
    driver.execute_script("arguments[0].style.border='4px solid red';", boton)
    time.sleep(0.4)

    try:
        boton.click()
    except Exception as e:
        print(f"[WARN] click normal falló en {descripcion}: {e}", file=sys.stderr)
        driver.execute_script("""
            var idBoton = arguments[0];
            var btn = document.getElementById(idBoton);
            if (btn) {
                btn.focus();
                if (typeof submitAction_win0 === 'function') {
                    submitAction_win0(document.win0, idBoton);
                } else {
                    btn.click();
                }
            }
        """, id_boton)

    time.sleep(3)
    aceptar_alerta_si_existe(driver)


def guardar_cambios(driver, wait, descripcion="Guardar"):
    print(f"[INFO] Haciendo click en {descripcion}.")

    switch_target(driver, wait)
    esperar_loader(driver)

    boton = wait.until(EC.element_to_be_clickable((By.ID, "#ICSave")))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", boton)
    time.sleep(0.4)
    driver.execute_script("arguments[0].style.border='4px solid red';", boton)
    time.sleep(0.4)

    try:
        boton.click()
    except Exception as e:
        print(f"[WARN] Click normal en Guardar falló: {e}", file=sys.stderr)
        driver.execute_script("""
            if (typeof setSaveText_win0 === 'function') { setSaveText_win0('Guardando...'); }
            if (typeof submitAction_win0 === 'function') {
                submitAction_win0(document.win0, '#ICSave');
            } else {
                arguments[0].click();
            }
        """, boton)

    time.sleep(8)
    aceptar_alerta_si_existe(driver)

    try:
        switch_target(driver, wait)
    except Exception:
        pass

    print(f"[INFO] ✅ {descripcion} ejecutado.")


def buscar_textbox_por_label(driver, label_texto):
    from helpers import normalizar_texto
    label_norm = normalizar_texto(label_texto)

    script = """
        const esperado = arguments[0];
        function norm(s) {
            return (s || '')
                .normalize('NFD')
                .replace(/[\\u0300-\\u036f]/g, '')
                .toUpperCase()
                .replace(/\\s+/g, ' ')
                .trim();
        }
        const labels = Array.from(document.querySelectorAll('label, span, div, td'));
        for (const lab of labels) {
            const txt = norm(lab.innerText || lab.textContent || '');
            if (!txt.includes(esperado)) continue;
            const forId = lab.getAttribute('for');
            if (forId) {
                const input = document.getElementById(forId);
                if (input && (input.tagName === 'INPUT' || input.tagName === 'TEXTAREA')) {
                    return input;
                }
            }
            const labId = lab.id;
            if (labId) {
                const input = document.querySelector(
                    'input[aria-describedby*="' + labId + '"], textarea[aria-describedby*="' + labId + '"]'
                );
                if (input) return input;
            }
        }
        return null;
    """

    elemento = driver.execute_script(script, label_norm)
    if elemento:
        return elemento

    raise Exception(f"No se encontró textbox por label: {label_texto}")