import os
import cv2
import numpy as np
import pytesseract
from PIL import Image
from src.bot.config import TESSERACT_PATH
from src.utils.paths import is_frozen, resource_path

if is_frozen():
    # Exe: gebündeltes Tesseract verwenden
    pytesseract.pytesseract.tesseract_cmd = resource_path("tesseract/tesseract.exe")
    os.environ["TESSDATA_PREFIX"] = resource_path("tesseract/tessdata")
elif TESSERACT_PATH:
    # Dev: Pfad aus der .env
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

# Helligkeitsschwelle für grauen/weißen Text
BRIGHTNESS_THRESHOLD = 130

# HSV-Farbbereiche für farbigen Text (Rot, Pink/Magenta)
_COLOR_MASKS = [
    # Rot (Tod-Meldungen) – HSV wraps bei 180→0
    (np.array([0,   120, 80]),  np.array([10,  255, 255])),
    (np.array([170, 120, 80]),  np.array([180, 255, 255])),
    # Pink / Magenta (Stammes-Kill-Meldungen)
    (np.array([140, 80,  80]),  np.array([170, 255, 255])),
]


def preprocess_for_ocr(bgr: np.ndarray) -> np.ndarray:
    """
    Kombiniert Helligkeits-Threshold (grauer Text) mit HSV-Farbmasken
    (roter/pinker Text). Gibt schwarzen Text auf weißem Hintergrund zurück.
    """
    # Skalieren für bessere OCR-Genauigkeit
    scale = 2
    bgr = cv2.resize(bgr, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

    # 1) Heller Text (grau/weiß) per Helligkeits-Threshold
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    _, brightness_mask = cv2.threshold(gray, BRIGHTNESS_THRESHOLD, 255, cv2.THRESH_BINARY)

    # 2) Farbiger Text (rot/pink) per HSV-Masken
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    color_mask = np.zeros(bgr.shape[:2], dtype=np.uint8)
    for lower, upper in _COLOR_MASKS:
        color_mask = cv2.bitwise_or(color_mask, cv2.inRange(hsv, lower, upper))

    # Beide Masken kombinieren
    combined = cv2.bitwise_or(brightness_mask, color_mask)

    # Invertieren: Tesseract erwartet schwarzen Text auf weiß
    return cv2.bitwise_not(combined)


def extract_text(bgr: np.ndarray) -> str:
    """Führt OCR auf dem Screenshot-Array durch und gibt den Rohtext zurück."""
    processed = preprocess_for_ocr(bgr)
    pil_img = Image.fromarray(processed)

    # PSM 6 = gleichmäßiger Textblock; OEM 3 = LSTM-Engine
    config = "--psm 6 --oem 3 -l eng"
    text = pytesseract.image_to_string(pil_img, config=config)
    return text.strip()
