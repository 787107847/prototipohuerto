#!/usr/bin/env python3
import os
import time

import cv2

from inference import (
    FRAME_PATH,
    INFER_PATH,
    META_PATH,
    FrameInferencer,
    load_labels,
    write_timestamp,
)

LABELS = load_labels()
inferencer = FrameInferencer(labels=LABELS)
print("✅ Modelo y etiquetas cargadas:", LABELS)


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
                continue

            cv2.imwrite(INFER_PATH, inferencer.infer_frame(img))
            write_timestamp(META_PATH)

        except Exception as e:
            print("Error general:", e)
            time.sleep(1)


if __name__ == "__main__":
    main()
