"""
paso_01_login.py
Login en el portal Centuria (PUCP) y navegación a la pantalla
de alta de persona (PERSONAL_DATA_ADD).
"""

import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

import os

import helpers_ps as ps

usuario  = os.environ.get("CENTURIA_USER")
password = os.environ.get("CENTURIA_PASS")

URL_LOGIN = "https://centuria.pucp.edu.pe/"
URL_ALTA  = (
    "https://drh.pucp.edu.pe/psp/HR91PRD/EMPLOYEE/HRMS/"
    "c/ADMINISTER_WORKFORCE_(GBL).PERSONAL_DATA_ADD.GBL"
    "?FolderPath=PORTAL_ROOT_OBJECT.HC_WORKFORCE_ADMINISTRATION"
    ".CO_PERSONAL_INFORMATION.HC_ADD_PERSON_2"
    "&IsFolder=false&IgnoreParamTempl=FolderPath%2cIsFolder"
)


def ejecutar(vars_data):
    driver = ps.driver
    wait   = ps.wait

    # ── Login ─────────────────────────────────────────────────────────────────
    print("[INFO] Iniciando sesión en Centuria.")
    driver.get(URL_LOGIN)

    dropdown_menu = wait.until(EC.element_to_be_clickable((
        By.CSS_SELECTOR,
        "#app > main > div > div:nth-child(2) > div > form > div:nth-child(1) > div > div"
    )))
    dropdown_menu.click()
    time.sleep(1)

    dropdown_option = wait.until(EC.element_to_be_clickable((
        By.CSS_SELECTOR,
        "#app > main > div > div:nth-child(2) > div > form > div:nth-child(1) > div > ul > li:nth-child(2)"
    )))
    dropdown_option.click()

    wait.until(EC.presence_of_element_located((By.ID, "userid"))).send_keys(usuario)
    driver.find_element(By.ID, "pwd").send_keys(password)

    boton_iniciar = wait.until(EC.element_to_be_clickable((
        By.CSS_SELECTOR,
        "#app > main > div > div:nth-child(2) > div > form > button"
    )))
    boton_iniciar.click()
    time.sleep(2)
    print("[INFO] ✅ Sesión iniciada.")

    # ── Navegar a Personal Data Add ────────────────────────────────────────────
    print("[INFO] Navegando a Personal Data Add.")
    driver.get(URL_ALTA)

    # ── Buscar por ID PUCP o añadir nuevo ────────────────────────────────────
    driver.switch_to.default_content()
    wait.until(EC.frame_to_be_available_and_switch_to_it((By.NAME, "TargetContent")))

    id_pucp = vars_data.get("id_pucp", "")
    if id_pucp:
        campo_id = wait.until(EC.presence_of_element_located((By.ID, "DERIVED_HR_EMPLID")))
        campo_id.clear()
        campo_id.send_keys(id_pucp)
        time.sleep(0.5)

    boton_anadir = wait.until(EC.presence_of_element_located((
        By.XPATH,
        "//input[@type='button' and @id='DERIVED_HCR_PER_ADD_PERSON_LINK' and @value='Añadir']"
    )))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", boton_anadir)
    time.sleep(0.5)
    driver.execute_script("arguments[0].style.border='4px solid red';", boton_anadir)
    time.sleep(0.5)
    driver.execute_script("""
        var btn = document.getElementById('DERIVED_HCR_PER_ADD_PERSON_LINK');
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
    time.sleep(3)
    print("[INFO] ✅ Paso 1 completado: navegación lista.")
