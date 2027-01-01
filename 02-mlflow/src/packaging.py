"""PyFunc packaging and parity checks introduced in 02-models/01-mlflow-models.ipynb."""
import base64
import json
import subprocess
import sys
from importlib.metadata import version
from io import BytesIO
from pathlib import Path
from shutil import copy2, copytree, which
from tempfile import TemporaryDirectory

import mlflow
import numpy as np
import pandas as pd
from PIL import Image

from .detector import predict as score_image
from .train import read_image


def log_candidate(root, source_run_id, input_example):
    # A local class travels with the pickle, so serving only needs src/detector.py.
    class AnomalyDetector(mlflow.pyfunc.PythonModel):
        def load_context(self, context):
            from src.detector import predict

            self.score_image = predict
            state = json.loads(Path(context.artifacts["model"]).read_text(encoding="utf-8"))
            self.center = np.asarray(state["center"], dtype=float)
            self.threshold = state["threshold"]

        def predict(self, context, model_input, params=None):
            rows = []
            for value in model_input["image_base64"]:
                with Image.open(BytesIO(base64.b64decode(value, validate=True))) as image:
                    row = self.score_image(image, self.center)
                row["is_anomaly"] = int(row["score"] > self.threshold)
                rows.append(row)
            return pd.DataFrame(rows, columns=["brightness", "score", "is_anomaly"])

    source_uri = f"runs:/{source_run_id}/bundle/model.json"
    with TemporaryDirectory() as tmp:
        code = Path(tmp) / "src"
        code.mkdir()
        copy2(root.parent / "shared/detector.py", code)
        state = mlflow.artifacts.download_artifacts(artifact_uri=source_uri, dst_path=tmp)
        info = mlflow.pyfunc.log_model(
            name="anomaly-detector",
            python_model=AnomalyDetector(),
            artifacts={"model": state},
            code_paths=[str(code)],
            extra_pip_requirements=[f"pillow=={version('pillow')}"],
            input_example=input_example,
        )
        return info.model_uri


def isolated_predictions(root, package, batch):
    project_uv = root.parent / ".venv-setup-tools/bin/uv.exe"
    uv = str(project_uv) if project_uv.is_file() else which("uv")
    if not uv:
        raise RuntimeError("Make uv available on the kernel PATH before running this check.")

    with TemporaryDirectory() as tmp:
        sandbox = Path(tmp).resolve()
        copytree(package, sandbox / "model")
        request = mlflow.models.convert_input_example_to_serving_input(batch)
        (sandbox / "images.json").write_text(request, encoding="utf-8")

        # uv creates the environment. MLflow runs inside it without a second installation.
        command = [
            uv, "--quiet", "run", "--isolated", "--no-project", "--python", sys.executable,
            "--with-requirements", "model/requirements.txt",
            "python", "-I", "-m", "mlflow", "models", "predict",
            "-m", "model", "-i", "images.json", "-o", "predictions.json",
            "--env-manager", "local",
        ]
        result = subprocess.run(command, cwd=sandbox, capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(result.stderr[-2000:])
        payload = json.loads((sandbox / "predictions.json").read_text(encoding="utf-8"))

    return pd.DataFrame(payload["predictions"] if isinstance(payload, dict) else payload)


def verify_package(root, model_uri, bundle, batch, names):
    detector_path = root.parent / "shared/detector.py"
    raw = root / "data/raw"
    package = Path(mlflow.artifacts.download_artifacts(artifact_uri=model_uri)).resolve()
    metadata = mlflow.models.Model.load(str(package / "MLmodel"))
    signature = metadata.signature
    requirements = (package / "requirements.txt").read_text(encoding="utf-8")
    assert "pillow==" in requirements.lower()
    assert "python_function" in metadata.flavors
    assert signature is not None and signature.inputs.input_names() == ["image_base64"]
    assert signature.outputs.input_names() == ["brightness", "score", "is_anomaly"]
    state_path = metadata.flavors["python_function"]["artifacts"]["model"]["path"]
    for filename in ["code/src/detector.py", state_path, "input_example.json"]:
        assert (package / filename).is_file(), filename
    assert json.loads((package / state_path).read_text(encoding="utf-8")) == bundle
    assert (package / "code/src/detector.py").read_bytes() == detector_path.read_bytes()
    center = np.asarray(bundle["center"], dtype=float)
    reference = pd.DataFrame([read_image(raw / name, score_image, center) for name in names])
    reference["is_anomaly"] = (reference["score"] > bundle["threshold"]).astype(int)

    def verify(label, actual):
        assert actual.shape == reference.shape and actual.columns.equals(reference.columns)
        fields = ["brightness", "score"]
        np.testing.assert_allclose(actual[fields], reference[fields], rtol=1e-7, atol=1e-9, equal_nan=False)
        np.testing.assert_array_equal(actual["is_anomaly"], reference["is_anomaly"])
        return {
            "Environment": label,
            "Images": len(actual),
            "Max brightness difference": (actual.brightness - reference.brightness).abs().max(),
            "Max score difference": (actual.score - reference.score).abs().max(),
            "Matching labels": (actual.is_anomaly == reference.is_anomaly).sum(),
        }


    predictions = mlflow.pyfunc.load_model(model_uri).predict(batch)
    isolated = isolated_predictions(root, package, batch)
    return pd.DataFrame([verify("Notebook", predictions), verify("Isolated", isolated)])
