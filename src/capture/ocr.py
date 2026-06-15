import cv2
import numpy as np
import pytesseract
from PIL import Image
from src.bot.config import TESSERACT_PATH

if TESSERACT_PATH:
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

# HSV-Farbbereiche für ARK-Log-Textfarben
# Format: (lower_bound, upper_bound)
ARK_LOG_COLORS = [
    # Gelb (Stammes-Log, allgemeine Events)
    (np.array([20, 80, 150]),  np.array([35, 255, 255])),
    # Rot (Tod, Alarm) – zwei Bereiche wegen HSV-Wrap
    (np.array([0,  100, 100]), np.array([8,  255, 255])),
    (np.array([172, 100, 100]), np.array([180, 255, 255])),
    # Pink / Magenta (Admin-Nachrichten)
    (np.array([140, 50, 150]), np.array([170, 255, 255])),
    # Weiß / Hellgrau (allgemeine Nachrichten)
    (np.array([0,   0,  190]), np.array([180, 40, 255])),
    # Grün (Levelup, Crafting)
    (np.array([40,  60, 120]), np.array([80, 255, 255])),
]


def _build_text_mask(bgr: np.ndarray) -> np.ndarray:
    """Erstellt eine binäre Maske aller Log-Textfarben."""
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    mask = np.zeros(bgr.shape[:2], dtype=np.uint8)
    for lower, upper in ARK_LOG_COLORS:
        mask = cv2.bitwise_or(mask, cv2.inRange(hsv, lower, upper))
    return mask


def preprocess_for_ocr(bgr: np.ndarray) -> np.ndarray:
    """
    Verarbeitet das Screenshot-Bild für optimale Texterkennung.
    Gibt ein Graustufenbild zurück: Text = schwarz, Hintergrund = weiß.
    """
    mask = _build_text_mask(bgr)

    # Leicht dilatieren damit einzelne Pixel verbunden bleiben
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
    mask = cv2.dilate(mask, kernel, iterations=1)

    # Invertieren: Tesseract arbeitet besser mit schwarzem Text auf weiß
    return cv2.bitwise_not(mask)


def extract_text(bgr: np.ndarray) -> str:
    """Führt OCR auf dem Screenshot-Array durch und gibt den Rohtext zurück."""
    processed = preprocess_for_ocr(bgr)
    pil_img = Image.fromarray(processed)

    # PSM 6 = gleichmäßiger Textblock; OEM 3 = LSTM-Engine
    config = "--psm 6 --oem 3 -l eng"
    text = pytesseract.image_to_string(pil_img, config=config)
    return text.strip()
