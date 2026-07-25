import numpy as np
import pytest

from conftest import import_api_module


def test_module_loads_model_and_default_labels(infer_daemon):
    assert infer_daemon.interpreter.model_path == infer_daemon.MODEL_PATH
    assert infer_daemon.interpreter.allocated is True
    assert infer_daemon.LABELS == {0: "menta", 1: "ruda"}


def test_labels_are_read_from_labels_file(tmp_path, monkeypatch):
    labels_file = tmp_path / "labels.txt"
    labels_file.write_text("menta\n\n  ruda  \nalbahaca\n")
    real_open = open

    def fake_open(path, *args, **kwargs):
        if path == "/var/www/ecofloat.site/ai/labels.txt":
            path = str(labels_file)
        return real_open(path, *args, **kwargs)

    monkeypatch.setattr("builtins.open", fake_open)
    module = import_api_module("infer_daemon")

    assert module.LABELS == {0: "menta", 1: "ruda", 2: "albahaca"}


def test_infer_frame_feeds_normalized_rgb_tensor(infer_daemon, fake_interpreter, image, monkeypatch):
    interpreter = fake_interpreter(infer_daemon, monkeypatch, input_shape=(1, 8, 12, 3))

    infer_daemon.infer_frame(image)

    assert interpreter.invocations == 1
    assert interpreter.given_tensor.shape == (1, 8, 12, 3)
    assert interpreter.given_tensor.dtype == np.float32
    assert interpreter.given_tensor.max() <= 1.0


def test_infer_frame_feeds_grayscale_tensor_for_single_channel_models(
    infer_daemon, fake_interpreter, image, monkeypatch
):
    interpreter = fake_interpreter(infer_daemon, monkeypatch, input_shape=(1, 8, 12, 1))

    infer_daemon.infer_frame(image)

    assert interpreter.given_tensor.shape == (1, 8, 12, 1)


def test_infer_frame_draws_only_boxes_above_threshold(
    infer_daemon, fake_interpreter, image, detection_outputs, monkeypatch
):
    fake_interpreter(infer_daemon, monkeypatch, outputs=detection_outputs)
    calls = []
    monkeypatch.setattr(infer_daemon.cv2, "rectangle", lambda *a, **k: calls.append(a))
    monkeypatch.setattr(infer_daemon.cv2, "putText", lambda *a, **k: calls.append(a))

    out = infer_daemon.infer_frame(image)

    assert out is not image
    # one rectangle + one label for the single detection scoring above 0.5
    assert len(calls) == 2
    rectangle_args = calls[0]
    assert rectangle_args[1] == (int(0.2 * 60), int(0.1 * 40))
    assert rectangle_args[2] == (int(0.6 * 60), int(0.5 * 40))
    assert rectangle_args[3] == infer_daemon.COLORS["menta"]
    assert "menta 0.90" in calls[1][1]


def test_infer_frame_falls_back_to_generic_label_and_color(
    infer_daemon, fake_interpreter, image, monkeypatch
):
    outputs = [
        np.array([[[0.0, 0.0, 1.0, 1.0]]], dtype=np.float32),
        np.array([[7.0]], dtype=np.float32),
        np.array([[0.8]], dtype=np.float32),
    ]
    fake_interpreter(infer_daemon, monkeypatch, outputs=outputs)
    texts = []
    monkeypatch.setattr(infer_daemon.cv2, "rectangle", lambda *a, **k: None)
    monkeypatch.setattr(infer_daemon.cv2, "putText", lambda *a, **k: texts.append(a))

    infer_daemon.infer_frame(image)

    assert texts[0][1].startswith("id7")
    assert texts[0][-2] == (255, 255, 0)


def test_infer_frame_handles_classification_models(
    infer_daemon, fake_interpreter, image, monkeypatch
):
    outputs = [np.array([[0.1, 0.7]], dtype=np.float32)]
    fake_interpreter(infer_daemon, monkeypatch, outputs=outputs)
    texts = []
    monkeypatch.setattr(infer_daemon.cv2, "putText", lambda *a, **k: texts.append(a))

    infer_daemon.infer_frame(image)

    assert texts[0][1] == "ruda 0.70"


def test_infer_frame_returns_copy_when_inference_fails(
    infer_daemon, fake_interpreter, image, monkeypatch
):
    interpreter = fake_interpreter(infer_daemon, monkeypatch)
    monkeypatch.setattr(
        interpreter, "get_tensor", lambda index: (_ for _ in ()).throw(RuntimeError("boom"))
    )

    out = infer_daemon.infer_frame(image)

    assert np.array_equal(out, image)


def test_main_writes_inferred_frame_and_timestamp(infer_daemon, tmp_path, monkeypatch):
    frame_path = tmp_path / "last_frame.jpg"
    out_path = tmp_path / "last_frame_infer.jpg"
    meta_path = tmp_path / "last_frame.txt"
    frame_path.write_bytes(b"not-a-real-jpeg")
    monkeypatch.setattr(infer_daemon, "FRAME_PATH", str(frame_path))
    monkeypatch.setattr(infer_daemon, "OUT_PATH", str(out_path))
    monkeypatch.setattr(infer_daemon, "META_PATH", str(meta_path))
    monkeypatch.setattr(infer_daemon, "infer_frame", lambda img: img)
    monkeypatch.setattr(
        infer_daemon.cv2, "imread", lambda path: np.zeros((4, 4, 3), dtype=np.uint8)
    )
    written = []
    monkeypatch.setattr(infer_daemon.cv2, "imwrite", lambda path, img: written.append(path))
    monkeypatch.setattr(infer_daemon.time, "sleep", lambda seconds: None)
    # Second loop iteration sees an unchanged mtime, then we stop the daemon.
    monkeypatch.setattr(infer_daemon.os.path, "getmtime", _stop_after(2, 1234.0))

    with pytest.raises(KeyboardInterrupt):
        infer_daemon.main()

    assert written == [str(out_path)]
    assert int(meta_path.read_text()) > 0


def test_main_skips_iteration_when_frame_is_missing(infer_daemon, tmp_path, monkeypatch):
    monkeypatch.setattr(infer_daemon, "FRAME_PATH", str(tmp_path / "missing.jpg"))
    sleeps = []

    def sleep(seconds):
        sleeps.append(seconds)
        if len(sleeps) == 3:
            raise KeyboardInterrupt

    monkeypatch.setattr(infer_daemon.time, "sleep", sleep)

    with pytest.raises(KeyboardInterrupt):
        infer_daemon.main()

    assert sleeps == [0.1, 0.1, 0.1]


def test_main_recovers_from_unexpected_errors(infer_daemon, tmp_path, monkeypatch):
    frame_path = tmp_path / "last_frame.jpg"
    frame_path.write_bytes(b"x")
    monkeypatch.setattr(infer_daemon, "FRAME_PATH", str(frame_path))
    monkeypatch.setattr(
        infer_daemon.os.path,
        "getmtime",
        lambda path: (_ for _ in ()).throw(OSError("disk gone")),
    )
    sleeps = []

    def sleep(seconds):
        sleeps.append(seconds)
        if len(sleeps) == 2:
            raise KeyboardInterrupt

    monkeypatch.setattr(infer_daemon.time, "sleep", sleep)

    with pytest.raises(KeyboardInterrupt):
        infer_daemon.main()

    assert sleeps == [1, 1]


def _stop_after(calls, mtime):
    state = {"n": 0}

    def getmtime(path):
        state["n"] += 1
        if state["n"] > calls:
            raise KeyboardInterrupt
        return mtime

    return getmtime
