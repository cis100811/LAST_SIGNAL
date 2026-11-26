"""Build the Windows release: PyInstaller one-folder + zip.  usage: python build.py"""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VERSION = "3.4.0"
NAME = "LAST_SIGNAL"
DIST = ROOT / "dist"
OUTZIP = ROOT / "release" / f"{NAME}_v{VERSION}_RPG_Windows.zip"


def main():
    ico = ROOT / "build" / "icon.ico"
    subprocess.run([sys.executable, str(ROOT / "tools" / "art" / "cover_icon.py")], cwd=ROOT, check=True)
    if (DIST / NAME).exists():
        shutil.rmtree(DIST / NAME)
    sep = ";"
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed", "--name", NAME,
           "--icon", str(ico), "--add-data", f"{ROOT / 'assets'}{sep}assets", "--add-data", f"{ROOT / 'data'}{sep}data",
           "--exclude-module", "scipy", "--exclude-module", "soundfile", "--exclude-module", "PIL",
           "--exclude-module", "tkinter", "--exclude-module", "pytest",
           "--distpath", str(DIST), "--workpath", str(ROOT / "build" / "work"), "--specpath", str(ROOT / "build"),
           str(ROOT / "main.py")]
    subprocess.run(cmd, cwd=ROOT, check=True)
    out = DIST / NAME
    shutil.copy(ROOT / "README.md", out / "README.md")
    shutil.copytree(ROOT / "licenses", out / "licenses", dirs_exist_ok=True)
    (out / "먼저_읽어주세요.txt").write_text(
        f"LAST SIGNAL {VERSION} (쯔꾸르 스타일 리메이크)\r\n\r\n압축을 모두 푼 뒤 LAST_SIGNAL.exe를 실행하세요.\r\n"
        "_internal 폴더는 실행 파일 옆에 그대로 두어야 합니다.\r\n조작법과 안내는 README.md를 참고하세요.\r\n", encoding="utf-8")
    # smoke test the frozen build
    r = subprocess.run([str(out / f"{NAME}.exe"), "--headless", "--frames", "120", "--user-data", str(ROOT / "build" / "smoke")],
                       cwd=out, timeout=120)
    if r.returncode != 0:
        raise SystemExit(f"frozen smoke test failed: {r.returncode}")
    OUTZIP.parent.mkdir(exist_ok=True)
    if OUTZIP.exists():
        OUTZIP.unlink()
    with zipfile.ZipFile(OUTZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(out.rglob("*")):
            if f.is_file():
                z.write(f, Path(NAME) / f.relative_to(out))
    h = hashlib.sha256(OUTZIP.read_bytes()).hexdigest()
    print(f"OK {OUTZIP}  {OUTZIP.stat().st_size / 1e6:.1f} MB  sha256 {h}")


if __name__ == "__main__":
    main()
