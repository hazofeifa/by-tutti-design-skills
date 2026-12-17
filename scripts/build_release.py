"""Build reproducible skill bundles, wheel and checksums into a new release folder."""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools._version import __version__
from tools.distribution import bundle, resources

def build(destination):
    out=Path(destination).resolve()
    out.mkdir(parents=True,exist_ok=False)
    # Build via local installed build backend; caller installs dependencies/build tools first.
    subprocess.run([sys.executable,"-m","pip","wheel","--no-build-isolation","--no-deps","--wheel-dir",str(out),str(ROOT)],check=True)
    expected = {'bytutti_assets/' + name.removeprefix('skills/'): raw for name, raw in resources().items()}
    with ZipFile(next(out.glob('*.whl'))) as wheel:
        actual = {name: wheel.read(name) for name in wheel.namelist() if name.startswith('bytutti_assets/') and not name.endswith('.py')}
    if actual != expected:
        raise ValueError('Wheel resources differ from source; clear stale build data and rebuild in a new destination')
    bundle(out/f"By_Tutti_Skills_{__version__}.zip",out/"individual")
    # Aggregate the 18 individually importable ZIPs (no generated artwork).
    with ZipFile(out/f"By_Tutti_Individual_Skills_{__version__}.zip","x",compression=ZIP_DEFLATED) as z:
        for p in sorted((out/"individual").glob("*.zip")):
            info=ZipInfo(p.name,date_time=(2020,1,1,0,0,0));info.compress_type=ZIP_DEFLATED
            info.external_attr=0o100644<<16;z.writestr(info,p.read_bytes())
    shutil.copyfile(ROOT/"install.py",out/"install.py")
    # Include license separately alongside binaries.
    shutil.copyfile(ROOT/"LICENSE",out/"LICENSE")
    names=[p for p in sorted(out.iterdir()) if p.is_file()]
    (out/"SHA256SUMS.txt").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in names),encoding="utf-8",newline="\n")
    print(json.dumps({"version":__version__,"artifacts":[p.name for p in names]+["SHA256SUMS.txt"]}))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("destination");a=p.parse_args()
    build(a.destination)
