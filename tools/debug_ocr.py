"""
Debug-Skript: Zeigt Screenshot, OCR-Rohtext und Parser-Ergebnis.
Ausführen mit: python tools/debug_ocr.py
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import cv2
from src.capture.screenshot import take_screenshot
from src.capture.ocr import extract_text, preprocess_for_ocr
from src.utils.log_parser import parse_log_lines
from src.bot.config import CAPTURE_REGION

def main():
    print(f"[INFO] Capture-Region: {CAPTURE_REGION}")
    print("[INFO] Mache Screenshot...")

    img = take_screenshot()
    print(f"[INFO] Screenshot-Größe: {img.shape[1]}x{img.shape[0]} px")

    # Original-Screenshot speichern
    cv2.imwrite("tools/debug_original.png", img)
    print("[INFO] Original gespeichert → tools/debug_original.png")

    # Vorverarbeitetes Bild speichern
    processed = preprocess_for_ocr(img)
    cv2.imwrite("tools/debug_processed.png", processed)
    print("[INFO] Verarbeitet gespeichert → tools/debug_processed.png")

    # OCR ausführen
    print("\n[OCR] Rohtext:")
    print("-" * 50)
    raw = extract_text(img)
    print(raw if raw else "(leer – nichts erkannt)")
    print("-" * 50)

    # Parser
    entries = parse_log_lines(raw)
    print(f"\n[PARSER] {len(entries)} Einträge erkannt:")
    for e in entries:
        print(f"  Day {e.day}, {e.time}: {e.content}")

    if not entries:
        print("\n  → Keine gültigen Log-Einträge gefunden.")
        print("  → Schau dir debug_original.png und debug_processed.png an.")
        print("  → Ist ARK geöffnet und sind Logs sichtbar?")

if __name__ == "__main__":
    main()
