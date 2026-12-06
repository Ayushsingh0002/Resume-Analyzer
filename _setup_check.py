import sys
import importlib

results = []
for mod in ["flask", "pdfplumber", "requests", "pytest"]:
    try:
        m = importlib.import_module(mod)
        results.append(f"{mod}: OK {getattr(m, '__version__', '?')}")
    except Exception as e:
        results.append(f"{mod}: FAIL {e}")

with open("_setup_check.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(results) + "\n")
    f.write("python: " + sys.version + "\n")
print("\n".join(results))
