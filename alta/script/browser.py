"""
browser.py
Inicializa el WebDriver de Chrome en modo headless y gestiona la grabación
de video (capturas de pantalla → MP4) durante el proceso de alta.
"""

import os
import sys
import time
import shutil
import tempfile
import threading
import atexit

import imageio.v2 as imageio
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager


CARPETA_VIDEOS = "/home/dgth/alta/videos"


# ══════════════════════════════════════════════════════════════════════════════
# INICIALIZAR NAVEGADOR
# ══════════════════════════════════════════════════════════════════════════════
def crear_driver():
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")

    service = Service(ChromeDriverManager().install())
    driver  = webdriver.Chrome(service=service, options=options)
    wait    = WebDriverWait(driver, 45)
    return driver, wait


# ══════════════════════════════════════════════════════════════════════════════
# GRABACIÓN DE VIDEO
# ══════════════════════════════════════════════════════════════════════════════
def obtener_ruta_video(nombre=""):
    os.makedirs(CARPETA_VIDEOS, exist_ok=True)
    nombre = nombre if nombre else "sin_nombre"
    return os.path.join(CARPETA_VIDEOS, f"{nombre}.mp4")


def iniciar_grabacion(driver, nombre=""):
    """
    Arranca un hilo que toma capturas cada 0.5 s.
    Devuelve (hilo, evento_stop, ruta_video, carpeta_frames).
    """
    os.makedirs(CARPETA_VIDEOS, exist_ok=True)
    ruta_video     = obtener_ruta_video(nombre)
    carpeta_frames = tempfile.mkdtemp(prefix="frames_", dir=CARPETA_VIDEOS)
    detener        = threading.Event()

    def _grabar():
        contador = 0
        while not detener.is_set():
            try:
                frame = os.path.join(carpeta_frames, f"frame_{contador:06d}.png")
                driver.save_screenshot(frame)
                contador += 1
            except Exception:
                pass
            time.sleep(0.5)

    hilo = threading.Thread(target=_grabar, daemon=True)
    hilo.start()
    return hilo, detener, ruta_video, carpeta_frames


def finalizar_grabacion(hilo, detener, ruta_video, carpeta_frames):
    """Detiene la grabación y ensambla el MP4."""
    detener.set()
    try:
        hilo.join(timeout=5)
    except Exception:
        pass
    try:
        frames = sorted([
            f for f in os.listdir(carpeta_frames)
            if f.startswith("frame_") and f.endswith(".png")
        ])
        if frames:
            with imageio.get_writer(
                ruta_video, fps=2, codec="libx264",
                pixelformat="yuv420p", macro_block_size=2
            ) as writer:
                for frame in frames:
                    imagen = imageio.imread(os.path.join(carpeta_frames, frame))
                    writer.append_data(imagen)
            print(f"[VIDEO] Guardado en: {ruta_video}")
    except Exception as e:
        print(f"[ERROR VIDEO] No se pudo generar el video: {e}", file=sys.stderr)
    finally:
        shutil.rmtree(carpeta_frames, ignore_errors=True)


def registrar_cierre_video(hilo, detener, ruta_video, carpeta_frames):
    """Registra finalizar_grabacion con atexit para asegurar su ejecución al salir."""
    atexit.register(finalizar_grabacion, hilo, detener, ruta_video, carpeta_frames)