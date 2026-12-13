from datetime import datetime, timedelta
import time
import os
import glob
import pandas as pd
from openpyxl import load_workbook

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC


USERNAME = os.environ["CAM_USERNAME"]
PASSWORD = os.environ["CAM_PASSWORD"]

LOGIN_URL = "https://cam.aitsecurity.com.pe/#/credential"
ACCESSCONTROL_URL = "https://cam.aitsecurity.com.pe/#/accesscontrol"
TARGET_DIR = "/home/dgth/marcaciones/data"

COLUMNS_TO_DROP = [
    "VEHÍCULO_ENTRADA", "VEHÍCULO_SALIDA", "OBSERVACIÓN", "ENTRADA",
    "TEMPERATURA_ENTRADA", "SALIDA", "TEMPERATURA_SALIDA", "TIPO_EQUIPO_ENTRADA",
    "GUARDIA_ENTRADA", "EQUIPO_ENTRADA", "TIPO_EQUIPO_SALIDA",
    "GUARDIA_SALIDA", "EQUIPO_SALIDA",
]


def ensure_directory(path):
    os.makedirs(path, exist_ok=True)


def check_directory_permissions(path):
    """Verifica que el directorio existe y tiene permisos de escritura."""
    if not os.path.exists(path):
        print(f"⚠️  El directorio NO existe: {path}")
        return False
    if not os.access(path, os.W_OK):
        print(f"⚠️  Sin permisos de escritura en: {path}")
        return False
    print(f"✓ Directorio OK (escritura habilitada): {path}")
    return True


def enable_headless_downloads(driver, download_dir):
    """
    CRÍTICO: Habilita descargas en modo headless via CDP.
    Sin esto, Chrome headless NO descarga archivos.
    """
    try:
        driver.execute_cdp_cmd("Browser.setDownloadBehavior", {
            "behavior": "allow",
            "downloadPath": download_dir,
            "eventsEnabled": True
        })
        print("✓ Descargas headless habilitadas via Browser.setDownloadBehavior")
    except Exception as e:
        print(f"Browser CDP falló ({e}), intentando Page.setDownloadBehavior...")
        try:
            driver.execute_cdp_cmd("Page.setDownloadBehavior", {
                "behavior": "allow",
                "downloadPath": download_dir
            })
            print("✓ Descargas headless habilitadas via Page.setDownloadBehavior")
        except Exception as e2:
            print(f"⚠️  No se pudo configurar CDP para descargas: {e2}")
            raise RuntimeError(
                "No se pudo habilitar descargas en modo headless. "
                "Verifica la versión de ChromeDriver."
            ) from e2


def block_polyfill_io(driver):
    """
    Bloquea requests a polyfill.io ANTES de navegar.
    Evita el diálogo nativo de HTTP Basic Auth que congela driver.get().
    """
    try:
        driver.execute_cdp_cmd("Network.enable", {})
        driver.execute_cdp_cmd("Network.setBlockedURLs", {
            "urls": ["*polyfill.io*"]
        })
        print("✓ polyfill.io bloqueado — diálogo de auth no aparecerá")
    except Exception as e:
        print(f"⚠️  No se pudo bloquear polyfill.io: {e}")


def click_element(driver, element):
    try:
        element.click()
    except Exception:
        driver.execute_script("arguments[0].click();", element)


def dispatch_events(driver, element):
    driver.execute_script("""
        arguments[0].dispatchEvent(new Event('input', { bubbles: true }));
        arguments[0].dispatchEvent(new Event('change', { bubbles: true }));
        arguments[0].dispatchEvent(new Event('blur', { bubbles: true }));
    """, element)


def get_yesterday_parts():
    y = datetime.now() - timedelta(days=1)
    print(f"DEBUG - Fecha calculada: {y}")
    return {
        "day": str(y.day),
        "month_index": str(y.month - 1),
        "year": str(y.year),
        "formatted": y.strftime("%d/%m/%Y"),
    }


def fill_login(driver, wait):
    user_input = wait.until(EC.presence_of_element_located((By.ID, "username")))
    pass_input = wait.until(EC.presence_of_element_located((By.ID, "password")))

    user_input.click()
    user_input.clear()
    user_input.send_keys(USERNAME)
    dispatch_events(driver, user_input)

    pass_input.click()
    pass_input.clear()
    pass_input.send_keys(PASSWORD)
    dispatch_events(driver, pass_input)

    pass_input.send_keys(Keys.TAB)
    time.sleep(1)


def get_login_button_when_enabled(driver, timeout=20):
    wait = WebDriverWait(driver, timeout)
    wait.until(
        lambda d: d.find_element(
            By.XPATH, "//button[.//span[normalize-space()='Ingresar']]"
        ).is_enabled()
    )
    return driver.find_element(
        By.XPATH, "//button[.//span[normalize-space()='Ingresar']]"
    )


def do_login(driver, wait):
    fill_login(driver, wait)
    login_button = get_login_button_when_enabled(driver, timeout=20)
    click_element(driver, login_button)
    print("Click en Ingresar.")


def handle_usar_aqui_modal(driver, timeout=12):
    try:
        wait = WebDriverWait(driver, timeout)
        usar_aqui_btn = wait.until(
            EC.presence_of_element_located((
                By.XPATH,
                "//button[contains(@class,'swal2-confirm') and normalize-space()='Usar aquí']"
            ))
        )
        print("Modal detectado. Haciendo click en 'Usar aquí'...")
        click_element(driver, usar_aqui_btn)
        time.sleep(2)
        return True
    except Exception:
        print("No apareció el modal 'Usar aquí'.")
        return False


def wait_post_login_stable(driver, timeout=8):
    end_time = time.time() + timeout
    last_url = None

    while time.time() < end_time:
        current_url = driver.current_url
        if current_url == last_url:
            time.sleep(1)
        else:
            last_url = current_url
            time.sleep(1)

    print("Vista estabilizada después del login.")
    print("URL actual post-login:", driver.current_url)


def go_to_accesscontrol(driver, wait):
    driver.get(ACCESSCONTROL_URL)
    wait.until(lambda d: "#/accesscontrol" in d.current_url)
    time.sleep(3)
    print("Ingresó a accesscontrol.")


def open_filter_panel(driver, wait):
    filter_button = wait.until(
        EC.presence_of_element_located((
            By.XPATH,
            "//button[.//span[contains(@class,'pi-filter')]]"
        ))
    )
    click_element(driver, filter_button)
    time.sleep(1)
    print("Filtro abierto.")


def open_start_calendar(driver, wait):
    start_calendar_button = wait.until(
        EC.presence_of_element_located((
            By.XPATH,
            "(//button[contains(@class,'p-datepicker-trigger') and .//span[contains(@class,'pi-calendar')]])[1]"
        ))
    )
    click_element(driver, start_calendar_button)
    time.sleep(1)
    print("Calendario de fecha inicio abierto.")


def enable_end_date_switch(driver, wait):
    switch_input = wait.until(
        EC.presence_of_element_located((
            By.XPATH,
            "//p-inputswitch[@formcontrolname='outIsDate']//input[@role='switch']"
        ))
    )

    if switch_input.get_attribute("aria-checked") == "true":
        print("El switch de fecha salida ya estaba activado.")
        return

    try:
        switch_input.click()
    except Exception:
        driver.execute_script("arguments[0].click();", switch_input)

    time.sleep(1)

    switch_input = driver.find_element(
        By.XPATH,
        "//p-inputswitch[@formcontrolname='outIsDate']//input[@role='switch']"
    )

    if switch_input.get_attribute("aria-checked") != "true":
        raise Exception("No se pudo activar el switch de Fecha Salida.")

    print("Estado final del switch Fecha Salida: true")


def open_end_calendar(driver, wait):
    end_calendar_button = wait.until(
        EC.presence_of_element_located((
            By.XPATH,
            "(//button[contains(@class,'p-datepicker-trigger') and .//span[contains(@class,'pi-calendar')]])[2]"
        ))
    )
    click_element(driver, end_calendar_button)
    time.sleep(1)
    print("Calendario de fecha salida abierto.")


def get_active_calendar_root(driver, wait):
    root_xpath = "(//div[contains(@class,'p-datepicker') and contains(@class,'p-component') and not(contains(@style,'display: none'))])[last()]"
    wait.until(EC.presence_of_element_located((By.XPATH, root_xpath)))
    return root_xpath


def select_date_in_active_calendar(driver, wait, target_day, target_month_index, target_year):
    print(f"DEBUG - Seleccionando fecha: día={target_day}, mes_index={target_month_index}, año={target_year}")

    calendar_root = get_active_calendar_root(driver, wait)

    month_select_el = wait.until(
        EC.presence_of_element_located((
            By.XPATH, f"{calendar_root}//select[contains(@class,'p-datepicker-month')]"
        ))
    )
    Select(month_select_el).select_by_value(target_month_index)
    print(f"Mes seleccionado: {target_month_index}")
    time.sleep(1.5)

    calendar_root = get_active_calendar_root(driver, wait)

    year_select_el = wait.until(
        EC.presence_of_element_located((
            By.XPATH, f"{calendar_root}//select[contains(@class,'p-datepicker-year')]"
        ))
    )
    Select(year_select_el).select_by_value(target_year)
    print(f"Año seleccionado: {target_year}")
    time.sleep(1.5)

    calendar_root = get_active_calendar_root(driver, wait)

    day_xpath = (
        f"{calendar_root}//table[contains(@class,'p-datepicker-calendar')]"
        f"//td[not(contains(@class,'p-datepicker-other-month'))]"
        f"//span[normalize-space()='{target_day}' and not(contains(@class,'p-disabled'))]"
    )

    day_element = wait.until(
        EC.element_to_be_clickable((By.XPATH, day_xpath))
    )
    click_element(driver, day_element)
    print(f"Día seleccionado: {target_day}")
    time.sleep(1)


def select_start_date(driver, wait, y):
    select_date_in_active_calendar(
        driver=driver,
        wait=wait,
        target_day=y["day"],
        target_month_index=y["month_index"],
        target_year=y["year"],
    )
    print("Fecha inicio seleccionada:", y["formatted"])


def select_end_date(driver, wait, y):
    select_date_in_active_calendar(
        driver=driver,
        wait=wait,
        target_day=y["day"],
        target_month_index=y["month_index"],
        target_year=y["year"],
    )
    print("Fecha salida seleccionada:", y["formatted"])


def click_filtrar(driver, wait):
    filtrar_button = wait.until(
        EC.presence_of_element_located((
            By.XPATH,
            "//button[@type='submit' and @form='modelFormFilter' and .//span[normalize-space()='Filtrar']]"
        ))
    )
    click_element(driver, filtrar_button)
    print("Click en Filtrar.")
    time.sleep(5)


def open_export_dropdown(driver, wait):
    export_menu_button = wait.until(
        EC.presence_of_element_located((
            By.XPATH,
            "//button[contains(@class,'dropdown-toggle') and .//i[normalize-space()='folder_open']]"
        ))
    )
    click_element(driver, export_menu_button)
    print("Menú de exportación abierto.")
    time.sleep(1)


def click_exportar(driver, wait):
    exportar_option = wait.until(
        EC.presence_of_element_located((
            By.XPATH,
            "//a[contains(@class,'dropdown-item') and contains(., 'Exportar')]"
        ))
    )

    href = exportar_option.get_attribute("href")
    tag = exportar_option.tag_name
    text = exportar_option.text
    print(f"DEBUG Exportar - tag: {tag}, text: '{text}', href: '{href}'")

    tabs_before = len(driver.window_handles)
    print(f"DEBUG - Pestañas abiertas antes del clic: {tabs_before}")

    click_element(driver, exportar_option)
    print("Click en Exportar.")

    time.sleep(3)

    tabs_after = len(driver.window_handles)
    print(f"DEBUG - Pestañas abiertas después del clic: {tabs_after}")

    if tabs_after > tabs_before:
        print("⚠️  Se abrió una nueva pestaña. Cambiando a ella...")
        driver.switch_to.window(driver.window_handles[-1])
        print(f"DEBUG - URL de la nueva pestaña: {driver.current_url}")
        time.sleep(2)

    print("Esperando a que inicie la descarga...")


def wait_for_download_complete(target_dir, file_pattern="AccessControl__export_*.xlsx", timeout=600, check_interval=2):
    print(f"Monitoreando descargas en: {target_dir}")
    print(f"Patrón de archivo: {file_pattern}")

    existing_files = set(glob.glob(os.path.join(target_dir, "*.xlsx")))
    print(f"Archivos .xlsx existentes antes de descarga: {len(existing_files)}")

    start_time = time.time()
    end_time = start_time + timeout

    file_found = None
    last_size = 0
    stable_count = 0
    required_stable_checks = 3

    while time.time() < end_time:
        elapsed = int(time.time() - start_time)

        crdownload_files = glob.glob(os.path.join(target_dir, "*.crdownload"))
        tmp_files = glob.glob(os.path.join(target_dir, "*.tmp"))
        pattern_path = os.path.join(target_dir, file_pattern)
        completed_files = glob.glob(pattern_path)

        if crdownload_files or tmp_files:
            active_file = (crdownload_files + tmp_files)[0]
            try:
                current_size = os.path.getsize(active_file)
                print(f"[{elapsed}s] Descargando... {current_size / (1024*1024):.2f} MB ({os.path.basename(active_file)})")
            except Exception:
                print(f"[{elapsed}s] Descargando... ({os.path.basename(active_file)})")

            stable_count = 0
            time.sleep(check_interval)
            continue

        if completed_files:
            latest_file = max(completed_files, key=os.path.getmtime)

            try:
                current_size = os.path.getsize(latest_file)

                if file_found == latest_file and current_size == last_size:
                    stable_count += 1
                    print(f"[{elapsed}s] Archivo estable ({stable_count}/{required_stable_checks}): "
                          f"{os.path.basename(latest_file)} - {current_size / (1024*1024):.2f} MB")

                    if stable_count >= required_stable_checks:
                        print(f"\n✓ Descarga completada exitosamente en {elapsed} segundos")
                        print(f"  Archivo: {os.path.basename(latest_file)}")
                        print(f"  Tamaño: {current_size / (1024*1024):.2f} MB")
                        return latest_file
                else:
                    if file_found != latest_file:
                        print(f"[{elapsed}s] Archivo detectado: {os.path.basename(latest_file)}")
                    else:
                        print(f"[{elapsed}s] Tamaño cambiando: {current_size / (1024*1024):.2f} MB")

                    file_found = latest_file
                    last_size = current_size
                    stable_count = 0

            except Exception as e:
                print(f"[{elapsed}s] Error al verificar archivo: {e}")
                stable_count = 0

        else:
            if elapsed % 10 == 0:
                if elapsed % 30 == 0 and elapsed > 0:
                    try:
                        all_files = os.listdir(target_dir)
                        print(f"[{elapsed}s] Contenido de {target_dir}: {all_files if all_files else '(vacío)'}")
                    except Exception as e:
                        print(f"[{elapsed}s] Error al listar directorio: {e}")
                else:
                    print(f"[{elapsed}s] Esperando inicio de descarga...")

        time.sleep(check_interval)

    raise TimeoutError(
        f"Timeout de {timeout}s alcanzado. "
        f"Archivo {'encontrado pero inestable' if file_found else 'no encontrado'}."
    )


def normalize_column_name(name):
    import unicodedata
    name = str(name).strip().upper()
    name = ''.join(
        c for c in unicodedata.normalize('NFD', name)
        if unicodedata.category(c) != 'Mn'
    )
    name = name.replace(' ', '').replace('_', '').replace('-', '')
    return name


def clean_exported_file(file_path, columns_to_drop):
    header_row = detect_header_row_excel(file_path)
    print(f"\nFila de encabezado detectada: {header_row + 1}")

    df = pd.read_excel(file_path, header=header_row, dtype=object)
    df = df.loc[:, ~df.columns.astype(str).str.match(r"^Unnamed")]
    df.columns = [str(c).strip() if not pd.isna(c) else "" for c in df.columns]

    print("\n" + "="*70)
    print("COLUMNAS ORIGINALES EN EL ARCHIVO:")
    print("="*70)
    for i, col in enumerate(df.columns, 1):
        print(f"{i:2d}. '{col}'")

    normalized_drop_set = {normalize_column_name(c) for c in columns_to_drop}

    columns_to_remove = []
    columns_to_keep = []

    for col in df.columns:
        if col == "":
            continue
        normalized = normalize_column_name(col)
        if normalized in normalized_drop_set:
            columns_to_remove.append(col)
        else:
            columns_to_keep.append(col)

    print("\n" + "="*70)
    print("COLUMNAS QUE SE ELIMINARÁN:")
    print("="*70)
    for col in columns_to_remove:
        print(f"✗ '{col}'")

    print("\n" + "="*70)
    print("COLUMNAS QUE SE MANTENDRÁN:")
    print("="*70)
    for col in columns_to_keep:
        print(f"✓ '{col}'")

    print(f"\nDimensión original: {df.shape}")

    if len(columns_to_keep) == 0:
        print("\n⚠️  ADVERTENCIA: No quedaría ninguna columna. El archivo NO será modificado.")
        return file_path

    df = df[columns_to_keep]
    print(f"Dimensión final: {df.shape}")

    df.to_excel(file_path, index=False)

    print("\n" + "="*70)
    print(f"✓ ARCHIVO PROCESADO EXITOSAMENTE")
    print("="*70)
    print(f"Ubicación: {file_path}")

    return file_path


def detect_header_row_excel(file_path, max_rows_to_scan=10):
    wb = load_workbook(file_path, read_only=True, data_only=True)
    ws = wb.active

    best_row_idx = 0
    best_count = -1

    for i, row in enumerate(ws.iter_rows(min_row=1, max_row=max_rows_to_scan, values_only=True), start=1):
        non_empty = sum(1 for cell in row if cell is not None and str(cell).strip() != "")
        if non_empty > best_count:
            best_count = non_empty
            best_row_idx = i - 1

    wb.close()
    return best_row_idx


def main():
    ensure_directory(TARGET_DIR)

    if not check_directory_permissions(TARGET_DIR):
        raise PermissionError(f"Sin acceso de escritura al directorio: {TARGET_DIR}")

    chrome_options = Options()
    prefs = {
        "download.default_directory": TARGET_DIR,
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True,
        "safebrowsing.disable_download_protection": True,
    }
    chrome_options.add_experimental_option("prefs", prefs)

    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_argument(
        "--user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )

    driver = webdriver.Chrome(options=chrome_options)

    enable_headless_downloads(driver, TARGET_DIR)
    block_polyfill_io(driver)  # ← CRÍTICO: bloquear antes del primer driver.get()

    wait = WebDriverWait(driver, 30)

    try:
        y = get_yesterday_parts()
        print("Fecha objetivo:", y["formatted"])

        driver.get(LOGIN_URL)
        do_login(driver, wait)
        handle_usar_aqui_modal(driver, timeout=12)
        wait_post_login_stable(driver, timeout=8)

        go_to_accesscontrol(driver, wait)
        open_filter_panel(driver, wait)

        open_start_calendar(driver, wait)
        select_start_date(driver, wait, y)

        enable_end_date_switch(driver, wait)
        open_end_calendar(driver, wait)
        select_end_date(driver, wait, y)

        click_filtrar(driver, wait)
        open_export_dropdown(driver, wait)
        click_exportar(driver, wait)

        latest_file = wait_for_download_complete(
            target_dir=TARGET_DIR,
            file_pattern="AccessControl__export_*.xlsx",
            timeout=600,
            check_interval=2
        )

        print(f"\n✓ Archivo descargado: {latest_file}")

        final_file = clean_exported_file(latest_file, COLUMNS_TO_DROP)

        print(f"\n{'='*70}")
        print("PROCESO COMPLETADO EXITOSAMENTE")
        print(f"{'='*70}")
        print(f"Archivo final: {final_file}")

    except TimeoutError as e:
        print("\n" + "!"*70)
        print("ERROR: TIMEOUT EN LA DESCARGA")
        print("!"*70)
        print(e)
    except Exception as e:
        print("\n" + "!"*70)
        print("ERROR EN EL PROCESO:")
        print("!"*70)
        print(e)
        import traceback
        traceback.print_exc()
        try:
            print(f"\nURL al fallar: {driver.current_url}")
        except Exception:
            pass
    finally:
        driver.quit()


if __name__ == "__main__":
    main()