import sys
from backend import run, export


if __name__ == "__main__":
    if "export" in sys.argv:
        export()
    else:
        run()
