import asyncio

import cv2
import numpy as np
import pytest


def test_module_loads_model_and_labels(stream_server):
    assert stream_server.interpreter.model_path == stream_server.MODEL_PATH
    assert stream_server.interpreter.allocated is True
    assert stream_server.LABELS == {1: "menta", 2: "ruda"}


def test_infer_frame_feeds_normalized_rgb_tensor(
    stream_server, fake_interpreter, image, monkeypatch
):
    interpreter = fake_interpreter(stream_server, monkeypatch, input_shape=(1, 8, 12, 3))

    stream_server.infer_frame(image)

    assert interpreter.invocations == 1
    assert interpreter.given_tensor.shape == (1, 8, 12, 3)
    assert interpreter.given_tensor.max() <= 1.0


def test_infer_frame_feeds_grayscale_tensor_for_single_channel_models(
    stream_server, fake_interpreter, image, monkeypatch
):
    interpreter = fake_interpreter(stream_server, monkeypatch, input_shape=(1, 8, 12, 1))

    stream_server.infer_frame(image)

    assert interpreter.given_tensor.shape == (1, 8, 12, 1)


def test_infer_frame_annotates_in_place_above_threshold(
    stream_server, fake_interpreter, image, monkeypatch
):
    outputs = [
        np.array([[[0.1, 0.2, 0.5, 0.6]]], dtype=np.float32),
        np.array([[1.0]], dtype=np.float32),
        np.array([[0.9]], dtype=np.float32),
    ]
    fake_interpreter(stream_server, monkeypatch, outputs=outputs)
    calls = []
    monkeypatch.setattr(stream_server.cv2, "rectangle", lambda *a, **k: calls.append(a))
    monkeypatch.setattr(stream_server.cv2, "putText", lambda *a, **k: calls.append(a))

    out = stream_server.infer_frame(image)

    assert out is image
    assert len(calls) == 2
    assert calls[0][1] == (int(0.2 * 60), int(0.1 * 40))
    assert calls[0][3] == stream_server.COLORS["menta"]
    assert "menta 0.90" in calls[1][1]


def test_infer_frame_ignores_low_scores(stream_server, fake_interpreter, image, monkeypatch):
    outputs = [
        np.array([[[0.1, 0.2, 0.5, 0.6]]], dtype=np.float32),
        np.array([[1.0]], dtype=np.float32),
        np.array([[0.2]], dtype=np.float32),
    ]
    fake_interpreter(stream_server, monkeypatch, outputs=outputs)
    calls = []
    monkeypatch.setattr(stream_server.cv2, "rectangle", lambda *a, **k: calls.append(a))

    stream_server.infer_frame(image)

    assert calls == []


def test_infer_frame_returns_input_when_inference_fails(
    stream_server, fake_interpreter, image, monkeypatch
):
    interpreter = fake_interpreter(stream_server, monkeypatch)
    monkeypatch.setattr(
        interpreter, "get_tensor", lambda index: (_ for _ in ()).throw(RuntimeError("boom"))
    )

    assert stream_server.infer_frame(image) is image


class FakeWebSocket:
    def __init__(self, messages):
        self._messages = messages

    async def __aiter__(self):
        for message in self._messages:
            yield message


def _jpeg_bytes():
    ok, buffer = cv2.imencode(".jpg", np.full((8, 8, 3), 200, dtype=np.uint8))
    assert ok
    return buffer.tobytes()


@pytest.fixture
def stream_paths(stream_server, tmp_path, monkeypatch):
    paths = {
        "frame": tmp_path / "last_frame.jpg",
        "infer": tmp_path / "last_frame_infer.jpg",
        "meta": tmp_path / "last_frame.txt",
    }
    monkeypatch.setattr(stream_server, "LAST_FRAME_FILE", str(paths["frame"]))
    monkeypatch.setattr(stream_server, "LAST_FRAME_INFER", str(paths["infer"]))
    monkeypatch.setattr(stream_server, "META_FILE", str(paths["meta"]))
    monkeypatch.setattr(stream_server, "TMP_META", str(paths["meta"]) + ".tmp")
    return paths


def test_handler_persists_frame_inference_and_timestamp(
    stream_server, stream_paths, fake_interpreter, monkeypatch
):
    fake_interpreter(stream_server, monkeypatch)
    payload = _jpeg_bytes()
    inferred = []
    monkeypatch.setattr(stream_server, "infer_frame", lambda img: inferred.append(img) or img)

    asyncio.run(stream_server.handler(FakeWebSocket([payload])))

    assert stream_paths["frame"].read_bytes() == payload
    assert stream_paths["infer"].exists()
    assert int(stream_paths["meta"].read_text()) > 0
    assert not (stream_paths["meta"].parent / (stream_paths["meta"].name + ".tmp")).exists()
    assert len(inferred) == 1


def test_handler_skips_inference_for_undecodable_frames(
    stream_server, stream_paths, monkeypatch
):
    monkeypatch.setattr(
        stream_server, "infer_frame", lambda img: pytest.fail("should not infer garbage")
    )

    asyncio.run(stream_server.handler(FakeWebSocket([b"not-a-jpeg"])))

    assert stream_paths["frame"].read_bytes() == b"not-a-jpeg"
    assert not stream_paths["infer"].exists()
    assert int(stream_paths["meta"].read_text()) > 0


def test_handler_keeps_serving_after_a_failing_frame(
    stream_server, stream_paths, fake_interpreter, monkeypatch
):
    fake_interpreter(stream_server, monkeypatch)
    monkeypatch.setattr(stream_server, "infer_frame", lambda img: img)
    payload = _jpeg_bytes()
    calls = {"n": 0}
    real_imwrite = stream_server.cv2.imwrite

    def flaky_imwrite(path, img):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("disk full")
        return real_imwrite(path, img)

    monkeypatch.setattr(stream_server.cv2, "imwrite", flaky_imwrite)

    asyncio.run(stream_server.handler(FakeWebSocket([payload, payload])))

    assert calls["n"] == 2
    assert stream_paths["infer"].exists()


def test_handler_survives_a_dropped_connection(stream_server, stream_paths):
    class DroppingWebSocket:
        async def __aiter__(self):
            raise ConnectionError("client went away")
            yield b""  # pragma: no cover - makes this an async generator

    asyncio.run(stream_server.handler(DroppingWebSocket()))

    assert not stream_paths["frame"].exists()
