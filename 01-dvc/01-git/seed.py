from pathlib import Path
import sys

Path("sample.txt").write_text(sys.argv[1] + "\n")
