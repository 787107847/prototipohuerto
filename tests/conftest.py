import importlib
import sys
import types
from pathlib import Path

import numpy as np
import pytest

APIS_DIR = Path(__file__).resolve().parents[1] / "webcodes" / "APIs"


class FakeInterpreter:
    """Stand-in for tflite_runtime.interpreter.Interpreter.

    Records the tensor it was fed and returns the outputs configured on it,
    so the surrounding pre/post-processing code can be exercised without a
    real model file.
    """

    def __init__(self, model_path=None, input_shape=(1, 24, 24, 3), outputs=None):
        self.model_path = model_path
        self.allocated = False
        self.input_shape = list(input_shape)
        self.outputs = outputs if outputs is not None else _detection_outputs()
        self.given_tensor = None
        self.invocations = 0

    def allocate_tensors(self):
        self.allocated = True

    def get_input_details(self):
        return [{"index": 0, "shape": np.array(self.input_shape)}]

    def get_output_details(self):
        return [{"index": i} for i in range(len(self.outputs))]

    def set_tensor(self, index, data):
        self.given_tensor = data

    def invoke(self):
        self.invocations += 1

    def get_tensor(self, index):
        return self.outputs[index]


def _detection_outputs():
    boxes = np.array([[[0.1, 0.2, 0.5, 0.6], [0.0, 0.0, 0.1, 0.1]]], dtype=np.float32)
    classes = np.array([[0.0, 1.0]], dtype=np.float32)
    scores = np.array([[0.9, 0.1]], dtype=np.float32)
    return [boxes, classes, scores]


@pytest.fixture
def detection_outputs():
    return _detection_outputs()


@pytest.fixture
def image():
    return np.full((40, 60, 3), 127, dtype=np.uint8)


def _install_fake_tflite():
    module = types.ModuleType("tflite_runtime")
    interpreter_module = types.ModuleType("tflite_runtime.interpreter")
    interpreter_module.Interpreter = FakeInterpreter
    module.interpreter = interpreter_module
    sys.modules["tflite_runtime"] = module
    sys.modules["tflite_runtime.interpreter"] = interpreter_module


def import_api_module(name):
    """Import a module from webcodes/APIs with tflite_runtime stubbed out."""
    _install_fake_tflite()
    if str(APIS_DIR) not in sys.path:
        sys.path.insert(0, str(APIS_DIR))
    sys.modules.pop(name, None)
    return importlib.import_module(name)


@pytest.fixture
def infer_daemon():
    return import_api_module("infer_daemon")


@pytest.fixture
def stream_server():
    return import_api_module("stream_server")


@pytest.fixture
def fake_interpreter():
    """Attach a fresh FakeInterpreter to an already imported API module."""

    def _attach(module, monkeypatch, input_shape=(1, 24, 24, 3), outputs=None):
        interpreter = FakeInterpreter(input_shape=input_shape, outputs=outputs)
        monkeypatch.setattr(module, "interpreter", interpreter)
        monkeypatch.setattr(module, "input_details", interpreter.get_input_details())
        monkeypatch.setattr(module, "output_details", interpreter.get_output_details())
        return interpreter

    return _attach
