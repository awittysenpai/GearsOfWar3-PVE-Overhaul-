import re
import sys
from pathlib import Path

def extract_class(upk_path: Path, class_name: str, out_dir: Path):
    data = upk_path.read_bytes()
    pat = re.compile(rb"class\s+" + re.escape(class_name.encode()) + rb"\b")
    m = pat.search(data)
    if not m:
        print(f"NOT FOUND: {class_name} in {upk_path.name}")
        return
    start = m.start()
    # Back up slightly if there are comments before 'class'
    # Find end: next NUL byte or binary header
    end = data.find(b"\x00", start)
    if end == -1:
        end = len(data)
    text = data[start:end].decode("latin1", errors="replace")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{class_name}.uc"
    out_file.write_text(text, encoding="utf-8", errors="replace")
    print(f"Extracted {class_name} -> {out_file} ({len(text):,} chars, {text.count(chr(10))+1} lines)")

if __name__ == "__main__":
    upk = Path(sys.argv[1])
    out = Path(sys.argv[2])
    for name in sys.argv[3:]:
        extract_class(upk, name, out)
