import os
import sys
import time
import shutil
import tempfile
import threading
import atexit

import numpy as np
import imageio.v2 as imageio

from config import CARPETA_VIDEOS


class Recorder:
    def __init__(self, driver, nombre_video):
        self.driver = driver
        self._finalizado = False
        self._detener = threading.Event()

        os.makedirs(CARPETA_VIDEOS, exist_ok=True)
        self.ruta_video = os.path.join(CARPETA_VIDEOS, f"{nombre_video}.mp4")
        self.carpeta_frames = tempfile.mkdtemp(prefix="frames_", dir=CARPETA_VIDEOS)

        self._hilo = threading.Thread(target=self._grabar, daemon=True)
        self._hilo.start()

        atexit.register(self.finalizar)

        print("[INFO] Grabación iniciada.")
        print(f"[INFO] Carpeta frames: {self.carpeta_frames}")
        print(f"[INFO] Video destino : {self.ruta_video}")

    def _grabar(self):
        contador = 0
        while not self._detener.is_set():
            try:
                frame = os.path.join(self.carpeta_frames, f"frame_{contador:06d}.png")
                self.driver.save_screenshot(frame)
                contador += 1
            except Exception:
                pass
            time.sleep(0.5)

    def finalizar(self):
        if self._finalizado:
            return
        self._finalizado = True
        self._detener.set()

        try:
            self._hilo.join(timeout=5)
        except Exception:
            pass

        try:
            frames = sorted([
                f for f in os.listdir(self.carpeta_frames)
                if f.startswith("frame_") and f.endswith(".png")
            ])

            print(f"[INFO] Frames capturados: {len(frames)}")

            if frames:
                def normalizar_frame(img):
                    h, w = img.shape[:2]
                    pad_h = h % 2
                    pad_w = w % 2
                    if pad_h or pad_w:
                        img = np.pad(img, ((0, pad_h), (0, pad_w), (0, 0)), mode="edge")
                    return img

                with imageio.get_writer(
                    self.ruta_video,
                    fps=2,
                    codec="libx264",
                    pixelformat="yuv420p",
                    macro_block_size=1
                ) as writer:
                    for frame in frames:
                        imagen = normalizar_frame(imageio.imread(os.path.join(self.carpeta_frames, frame)))
                        writer.append_data(imagen)

                print(f"[VIDEO] Guardado en: {self.ruta_video}")

                if os.path.exists(self.ruta_video):
                    print(f"[VIDEO] Tamaño: {os.path.getsize(self.ruta_video)} bytes")
            else:
                print("[WARN VIDEO] No se capturaron frames. No se generó video.", file=sys.stderr)

        except Exception as e:
            print(f"[ERROR VIDEO] No se pudo generar el video: {e}", file=sys.stderr)

        finally:
            shutil.rmtree(self.carpeta_frames, ignore_errors=True)