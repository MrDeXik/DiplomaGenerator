"""Windowless Windows entry point for the portable desktop package."""
import ctypes
import os
import sys
import traceback
from pathlib import Path


def main():
    folder = Path(__file__).resolve().parent
    log = folder / "DiplomaGenerator.log"
    try:
        os.chdir(folder)
        with log.open("w", encoding="utf-8", buffering=1) as stream:
            sys.stdout = sys.stderr = stream
            try:
                from editor import run
                run()
            except Exception:
                traceback.print_exc()
                raise
            finally:
                sys.stdout = sys.__stdout__
                sys.stderr = sys.__stderr__
    except Exception as exc:
        ctypes.windll.user32.MessageBoxW(None, f"{exc}\n\nApp folder: {folder}\n"
                                        "Use a writable folder and keep all extracted files together.",
                                        "Diploma Generator could not start", 0x10)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
