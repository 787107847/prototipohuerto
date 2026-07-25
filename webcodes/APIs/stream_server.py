#!/usr/bin/env python3
import asyncio
import websockets
import time
import os
import cv2
import numpy as np
from tflite_runtime.interpreter import Interpreter
import json
import hmac
import urllib.parse

# Rutas
LAST_FRAME_FILE = "/var/www/ecofloat.site/last_frame.jpg"
LAST_FRAME_INFER = "/var/www/ecofloat.site/last_frame_infer.jpg"
META_FILE = "/var/www/ecofloat.site/last_frame.txt"
TMP_META = META_FILE + ".tmp"

MODEL_PATH = "/var/www/ecofloat.site/ai/model.lite"
LABELS_PATH = "/var/www/ecofloat.site/ai/labels.json"

# Seguridad: token compartido que debe enviar el dispositivo y tamaño máximo de frame.
# El token viaja como query string (?token=...) o cabecera X-Api-Key.
STREAM_TOKEN = os.environ.get("STREAM_TOKEN", "")
BIND_HOST = os.environ.get("STREAM_BIND", "0.0.0.0")
BIND_PORT = int(os.environ.get("STREAM_PORT", "9876"))
MAX_FRAME_BYTES = int(os.environ.get("STREAM_MAX_FRAME_BYTES", str(2 * 1024 * 1024)))

# Cargar modelo TFLite
interpreter = Interpreter(model_path=MODEL_PATH)
interpreter.allocate_tensors()
input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()

# Cargar etiquetas (ajustadas manualmente)
LABELS = {1: "menta", 2: "ruda"}
COLORS = {"menta": (0, 255, 0), "ruda": (255, 0, 0)}

print("✅ Modelo cargado, esperando frames...")

def infer_frame(img):
    try:
        # Convertir a escala de grises si es monocanal
        if input_details[0]['shape'][3] == 1:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            resized = cv2.resize(gray, (input_details[0]['shape'][2], input_details[0]['shape'][1]))
            input_data = np.expand_dims(resized.astype(np.float32) / 255.0, axis=(0, 3))
        else:
            resized = cv2.resize(img, (input_details[0]['shape'][2], input_details[0]['shape'][1]))
            input_data = np.expand_dims(resized.astype(np.float32) / 255.0, axis=0)

        interpreter.set_tensor(input_details[0]['index'], input_data)
        interpreter.invoke()

        boxes = interpreter.get_tensor(output_details[0]['index'])[0]
        classes = interpreter.get_tensor(output_details[1]['index'])[0]
        scores = interpreter.get_tensor(output_details[2]['index'])[0]

        h, w = img.shape[:2]
        for i in range(len(scores)):
            if scores[i] > 0.5:
                ymin, xmin, ymax, xmax = boxes[i]
                label_id = int(classes[i])
                label = LABELS.get(label_id, f"id{label_id}")
                color = COLORS.get(label, (255, 255, 0))
                cv2.rectangle(img, (int(xmin*w), int(ymin*h)), (int(xmax*w), int(ymax*h)), color, 2)
                cv2.putText(img, f"{label} {scores[i]:.2f}", (int(xmin*w), int(ymin*h)-10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        return img
    except Exception as e:
        print("Error en inferencia:", e)
        return img

def is_authorized(websocket):
    if not STREAM_TOKEN:
        return False
    request = getattr(websocket, "request", None)
    headers = request.headers if request is not None else websocket.request_headers
    path = request.path if request is not None else websocket.path
    header_token = headers.get("X-Api-Key") or ""
    query = urllib.parse.urlparse(path).query
    query_token = urllib.parse.parse_qs(query).get("token", [""])[0]
    return hmac.compare_digest(header_token, STREAM_TOKEN) or hmac.compare_digest(query_token, STREAM_TOKEN)


async def handler(websocket):
    if not is_authorized(websocket):
        print("⛔ Cliente rechazado (token inválido o STREAM_TOKEN sin configurar)")
        await websocket.close(code=1008, reason="unauthorized")
        return

    print("📡 Cliente conectado")
    try:
        async for message in websocket:
            try:
                if not isinstance(message, (bytes, bytearray)) or len(message) > MAX_FRAME_BYTES:
                    print("⚠️ Frame descartado (tipo o tamaño inválido)")
                    continue

                # Guardar frame original
                tmp_img = LAST_FRAME_FILE + ".tmp"
                with open(tmp_img, "wb") as f:
                    f.write(message)
                os.replace(tmp_img, LAST_FRAME_FILE)

                # Inferir y guardar resultado
                img = cv2.imdecode(np.frombuffer(message, np.uint8), cv2.IMREAD_COLOR)
                if img is not None:
                    out = infer_frame(img)
                    cv2.imwrite(LAST_FRAME_INFER, out)

                # Actualizar meta (timestamp)
                ts = str(int(time.time() * 1000))
                with open(TMP_META, "w") as m:
                    m.write(ts)
                os.replace(TMP_META, META_FILE)

            except Exception as e:
                print("Error procesando frame:", e)
    except Exception as e:
        print("Conexión cerrada:", e)

async def main():
    if not STREAM_TOKEN:
        print("⚠️ STREAM_TOKEN no está definido: se rechazarán todas las conexiones.")
    async with websockets.serve(handler, BIND_HOST, BIND_PORT, max_size=MAX_FRAME_BYTES):
        print(f"🌐 Servidor WebSocket activo en {BIND_HOST}:{BIND_PORT}")
        await asyncio.Future()  # corre por siempre

if __name__ == "__main__":
    asyncio.run(main())
