#!/usr/bin/env python3
import os
import time
import cv2
import numpy as np
from tflite_runtime.interpreter import Interpreter

MODEL_PATH = "/var/www/ecofloat.site/ai/model.lite"
LABELS_PATH = "/var/www/ecofloat.site/ai/labels.txt"
FRAME_PATH = "/var/www/ecofloat.site/last_frame.jpg"
OUT_PATH = "/var/www/ecofloat.site/last_frame_infer.jpg"
META_PATH = "/var/www/ecofloat.site/last_frame.txt"

interpreter = Interpreter(model_path=MODEL_PATH)
interpreter.allocate_tensors()
input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()

# Leer etiquetas
try:
    with open(LABELS_PATH, "r") as f:
        lines = [x.strip() for x in f.readlines() if x.strip()]
        LABELS = {i: name for i, name in enumerate(lines)}
except Exception as e:
    print("⚠️ No se pudieron cargar etiquetas:", e)
    LABELS = {0: "menta", 1: "ruda"}

print("✅ Modelo y etiquetas cargadas:", LABELS)

COLORS = {"menta": (0, 255, 0), "ruda": (255, 0, 0)}

def infer_frame(img):
    ih, iw = input_details[0]['shape'][1:3]
    h, w = img.shape[:2]

    # Convertir según tipo de entrada
    if input_details[0]['shape'][3] == 1:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        resized = cv2.resize(gray, (iw, ih))
        input_data = np.expand_dims(resized.astype(np.float32) / 255.0, axis=(0, 3))
    else:
        resized = cv2.resize(img, (iw, ih))
        input_data = np.expand_dims(resized.astype(np.float32) / 255.0, axis=0)

    interpreter.set_tensor(input_details[0]['index'], input_data)
    interpreter.invoke()

    # Detectar tipo de salida
    output_count = len(output_details)
    img_out = img.copy()

    try:
        # Detección (boxes, classes, scores)
        if output_count >= 3:
            boxes = interpreter.get_tensor(output_details[0]['index'])[0]
            classes = interpreter.get_tensor(output_details[1]['index'])[0]
            scores = interpreter.get_tensor(output_details[2]['index'])[0]
            for i in range(len(scores)):
                if scores[i] > 0.5:
                    ymin, xmin, ymax, xmax = boxes[i]
                    label_id = int(classes[i])
                    label = LABELS.get(label_id, f"id{label_id}")
                    color = COLORS.get(label, (255, 255, 0))
                    cv2.rectangle(img_out,
                                  (int(xmin*w), int(ymin*h)),
                                  (int(xmax*w), int(ymax*h)),
                                  color, 2)
                    cv2.putText(img_out, f"{label} {scores[i]:.2f}",
                                (int(xmin*w), int(ymin*h)-10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        else:
            # Clasificación simple
            preds = interpreter.get_tensor(output_details[0]['index'])[0]
            label_id = int(np.argmax(preds))
            conf = float(np.max(preds))
            label = LABELS.get(label_id, f"id{label_id}")
            color = COLORS.get(label, (255, 255, 0))
            cv2.putText(img_out, f"{label} {conf:.2f}",
                        (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
    except Exception as e:
        print("Error en infer_frame:", e)

    return img_out


def main():
    print("🚀 Inferencia en tiempo real iniciada...")
    last_mod = 0
    while True:
        try:
            if not os.path.exists(FRAME_PATH):
                time.sleep(0.1)
                continue

            mod = os.path.getmtime(FRAME_PATH)
            if mod == last_mod:
                time.sleep(0.1)
                continue
            last_mod = mod

            img = cv2.imread(FRAME_PATH)
            if img is None:
                print(f"⚠️ No se pudo leer el frame: {FRAME_PATH}")
                time.sleep(0.1)
                continue

            result = infer_frame(img)
            cv2.imwrite(OUT_PATH, result)

            with open(META_PATH, "w") as f:
                f.write(str(int(time.time() * 1000)))

        except Exception as e:
            print("Error general:", e)
            time.sleep(1)


if __name__ == "__main__":
    main()
