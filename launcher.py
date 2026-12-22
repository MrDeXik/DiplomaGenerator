"""Entry point for the windowed Windows build."""
import os
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path


def main():
    location = sys.executable if getattr(sys, "frozen", False) else __file__
    folder = Path(location).resolve().parent
    os.chdir(folder)
    with (folder / "DiplomaGenerator.log").open("w", encoding="utf-8", buffering=1) as log:
        with redirect_stdout(log), redirect_stderr(log):
            from editor import run
            run()


if __name__ == "__main__":
    main()
