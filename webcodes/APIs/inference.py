#!/usr/bin/env python3
"""Utilidades compartidas de inferencia TFLite y escritura de archivos."""
import os
import time

import cv2
import numpy as np
from tflite_runtime.interpreter import Interpreter

BASE_DIR = "/var/www/ecofloat.site"
MODEL_PATH = os.path.join(BASE_DIR, "ai/model.lite")
LABELS_PATH = os.path.join(BASE_DIR, "ai/labels.txt")
FRAME_PATH = os.path.join(BASE_DIR, "last_frame.jpg")
INFER_PATH = os.path.join(BASE_DIR, "last_frame_infer.jpg")
META_PATH = os.path.join(BASE_DIR, "last_frame.txt")

DEFAULT_LABELS = {0: "menta", 1: "ruda"}
COLORS = {"menta": (0, 255, 0), "ruda": (255, 0, 0)}
DEFAULT_COLOR = (255, 255, 0)
SCORE_THRESHOLD = 0.5


def load_labels(labels_path=LABELS_PATH, default=None):
    """Lee un archivo de etiquetas (una por línea) indexado desde 0."""
    default = DEFAULT_LABELS if default is None else default
    try:
        with open(labels_path, "r") as f:
            lines = [x.strip() for x in f.readlines() if x.strip()]
        return {i: name for i, name in enumerate(lines)}
    except Exception as e:
        print("⚠️ No se pudieron cargar etiquetas:", e)
        return dict(default)


def write_atomic(path, data, mode="wb"):
    """Escribe en un archivo temporal y lo mueve, para evitar lecturas parciales."""
    tmp = path + ".tmp"
    with open(tmp, mode) as f:
        f.write(data)
    os.replace(tmp, path)


def write_timestamp(path=META_PATH):
    """Guarda el timestamp actual en milisegundos."""
    write_atomic(path, str(int(time.time() * 1000)), mode="w")


class FrameInferencer:
    """Envuelve un intérprete TFLite y dibuja el resultado sobre el frame."""

    def __init__(self, model_path=MODEL_PATH, labels=None, colors=None):
        self.interpreter = Interpreter(model_path=model_path)
        self.interpreter.allocate_tensors()
        self.input_details = self.interpreter.get_input_details()
        self.output_details = self.interpreter.get_output_details()
        self.labels = DEFAULT_LABELS if labels is None else labels
        self.colors = COLORS if colors is None else colors

    def label_and_color(self, label_id):
        label = self.labels.get(label_id, f"id{label_id}")
        return label, self.colors.get(label, DEFAULT_COLOR)

    def _prepare_input(self, img):
        shape = self.input_details[0]["shape"]
        ih, iw = shape[1], shape[2]

        # Convertir según tipo de entrada
        if shape[3] == 1:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            resized = cv2.resize(gray, (iw, ih))
            return np.expand_dims(resized.astype(np.float32) / 255.0, axis=(0, 3))

        resized = cv2.resize(img, (iw, ih))
        return np.expand_dims(resized.astype(np.float32) / 255.0, axis=0)

    def _draw_detections(self, img_out):
        h, w = img_out.shape[:2]
        boxes = self.interpreter.get_tensor(self.output_details[0]["index"])[0]
        classes = self.interpreter.get_tensor(self.output_details[1]["index"])[0]
        scores = self.interpreter.get_tensor(self.output_details[2]["index"])[0]

        for i in range(len(scores)):
            if scores[i] <= SCORE_THRESHOLD:
                continue
            ymin, xmin, ymax, xmax = boxes[i]
            label, color = self.label_and_color(int(classes[i]))
            cv2.rectangle(img_out,
                          (int(xmin * w), int(ymin * h)),
                          (int(xmax * w), int(ymax * h)),
                          color, 2)
            cv2.putText(img_out, f"{label} {scores[i]:.2f}",
                        (int(xmin * w), int(ymin * h) - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

    def _draw_classification(self, img_out):
        preds = self.interpreter.get_tensor(self.output_details[0]["index"])[0]
        label, color = self.label_and_color(int(np.argmax(preds)))
        cv2.putText(img_out, f"{label} {float(np.max(preds)):.2f}",
                    (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)

    def infer_frame(self, img, copy=True):
        """Devuelve el frame anotado; nunca lanza excepción."""
        img_out = img.copy() if copy else img
        try:
            self.interpreter.set_tensor(self.input_details[0]["index"],
                                        self._prepare_input(img))
            self.interpreter.invoke()

            # Detección (boxes, classes, scores) o clasificación simple
            if len(self.output_details) >= 3:
                self._draw_detections(img_out)
            else:
                self._draw_classification(img_out)
        except Exception as e:
            print("Error en inferencia:", e)

        return img_out
