"""Download the PSPLIB J30 instances and their optimal makespans into data/."""

import hashlib
import io
import urllib.request
import zipfile
from pathlib import Path

BASE = "https://www.om-db.wi.tum.de/psplib/"
DATA = Path(__file__).resolve().parents[1] / "data"


def fetch(query: str, sha256: str) -> bytes:
    with urllib.request.urlopen(BASE + query, timeout=60) as response:
        content = response.read()
    if hashlib.sha256(content).hexdigest() != sha256:
        raise SystemExit(f"{query}: the file differs from the one this project was checked against")
    return content


def main() -> None:
    archive = fetch(
        "download_dataset.php?set=j30&mode=sm&format=zip",
        "acd65524b95108a7ba08c1e512ffc6d028e9ba86a2a898b4462f71953e0f8467",
    )
    optima = fetch(
        "download_solution.php?set=j30&mode=sm&type=opt",
        "9036456d909d5d2102975c13dd6fe36fe503b3ed1df5b91fa652aa7dc9648ee3",
    )
    target = DATA / "j30"
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        for name in z.namelist():
            if name.endswith(".sm"):
                (target / Path(name).name).write_bytes(z.read(name))
    (DATA / "j30opt.sm").write_bytes(optima)
    print(f"{len(list(target.glob('*.sm')))} instances in {target}")


if __name__ == "__main__":
    main()
