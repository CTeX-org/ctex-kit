"""Supply the six Yinshui fonts to CI when TeX Live does not provide them."""

import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZipFile

URL = "https://github.com/CTeX-org/yinshui/releases/download/v0.150/yinshui-0.150-ctan.zip"
SHA256 = "19562e00cd4b385277273c24c8fdbe500661f63582ab04eb60dc61d96cd886d7"
FONTS = (
    "YinshuiSong-Regular.ttf",
    "YinshuiSong-Bold.ttf",
    "YinshuiHei-Regular.ttf",
    "YinshuiHei-Bold.ttf",
    "YinshuiWenKai-Regular.ttf",
    "YinshuiZhuqueFang-Regular.ttf",
)


def missing_fonts():
    return [name for name in FONTS if subprocess.run(["kpsewhich", name], stdout=subprocess.DEVNULL).returncode]


def install(archive, home):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA256:
        raise SystemExit("Yinshui v0.150: unexpected archive SHA-256")
    dest = home / "fonts/truetype/public/yinshui"
    dest.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive) as package:
        for name in FONTS:
            with package.open("yinshui/" + name) as src, (dest / name).open("wb") as out:
                shutil.copyfileobj(src, out)


def main():
    if not missing_fonts():
        print("All six Yinshui fonts are already available to TeX.")
        return
    if tlmgr := shutil.which("tlmgr"):
        print("Trying tlmgr install yinshui.", flush=True)
        try:
            subprocess.run([tlmgr, "install", "yinshui"], check=False)
        except OSError as error:
            print(f"Could not run tlmgr: {error}", flush=True)
        if not missing_fonts():
            print("All six Yinshui fonts are available after tlmgr install.")
            return

    home = Path(subprocess.check_output(["kpsewhich", "-var-value=TEXMFHOME"], text=True).strip())
    if not home.is_absolute():
        raise SystemExit("Expected an absolute TEXMFHOME path")
    print("Installing Yinshui v0.150 from GitHub Releases.", flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "yinshui.zip"
        subprocess.run(["curl", "-fsSL", "--retry", "3", "--max-time", "180", "-o", str(archive), URL], check=True)
        install(archive, home)
    # Some TeX Live setups use the same directory for TEXMFHOME and the
    # database-only TEXMFLOCAL tree. New files then need an updated ls-R.
    if missing_fonts():
        subprocess.run(["mktexlsr", str(home)], check=True)
    if missing := missing_fonts():
        raise SystemExit("TeX cannot find: " + ", ".join(missing))


if __name__ == "__main__":
    main()
