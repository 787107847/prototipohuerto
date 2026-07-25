#!/usr/bin/env python3
import asyncio
import websockets
import time
import os
import cv2
import numpy as np
from tflite_runtime.interpreter import Interpreter
import json

# Rutas
LAST_FRAME_FILE = "/var/www/ecofloat.site/last_frame.jpg"
LAST_FRAME_INFER = "/var/www/ecofloat.site/last_frame_infer.jpg"
META_FILE = "/var/www/ecofloat.site/last_frame.txt"
TMP_META = META_FILE + ".tmp"

MODEL_PATH = "/var/www/ecofloat.site/ai/model.lite"
LABELS_PATH = "/var/www/ecofloat.site/ai/labels.json"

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

async def handler(websocket):
    print("📡 Cliente conectado")
    try:
        async for message in websocket:
            try:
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
                else:
                    print("⚠️ No se pudo decodificar el frame recibido (imdecode devolvió None)")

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
    async with websockets.serve(handler, "0.0.0.0", 9876):
        print("🌐 Servidor WebSocket activo en puerto 9876")
        await asyncio.Future()  # corre por siempre

if __name__ == "__main__":
    asyncio.run(main())
