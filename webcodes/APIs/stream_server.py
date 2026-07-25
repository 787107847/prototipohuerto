#!/usr/bin/env python3
import asyncio

import cv2
import numpy as np
import websockets

from inference import (
    FRAME_PATH,
    INFER_PATH,
    META_PATH,
    FrameInferencer,
    write_atomic,
    write_timestamp,
)

# Etiquetas ajustadas manualmente al modelo de detección
LABELS = {1: "menta", 2: "ruda"}

inferencer = FrameInferencer(labels=LABELS)
print("✅ Modelo cargado, esperando frames...")


async def handler(websocket):
    print("📡 Cliente conectado")
    try:
        async for message in websocket:
            try:
                # Guardar frame original
                write_atomic(FRAME_PATH, message)

                # Inferir y guardar resultado
                img = cv2.imdecode(np.frombuffer(message, np.uint8), cv2.IMREAD_COLOR)
                if img is not None:
                    cv2.imwrite(INFER_PATH, inferencer.infer_frame(img, copy=False))

                # Actualizar meta (timestamp)
                write_timestamp(META_PATH)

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
