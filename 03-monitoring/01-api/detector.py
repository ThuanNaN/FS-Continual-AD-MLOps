from PIL import Image
import numpy as np


def features(image):
    gray = image.convert("L").resize((16, 16), Image.Resampling.BILINEAR)
    return np.asarray(gray, dtype=float).flatten() / 255


def predict(image, center):
    x = features(image)
    return {"brightness": float(x.mean()), "score": float(np.mean(np.abs(x - center)))}
