import sys

if __name__ == "__main__":
    # Sub-Modus: Region-Selektor (vom GUI in eigenem Prozess gestartet)
    if "--select-region" in sys.argv:
        from src.gui.region_select import main as select_region
        select_region()
    else:
        from src.gui.app import run_app
        run_app()
