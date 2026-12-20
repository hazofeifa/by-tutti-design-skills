"""Create a private Python virtual environment and install By Tutti; no global changes."""
import argparse
import subprocess
import sys
import venv
from pathlib import Path

def install(destination, wheel=None, vision=False, wheelhouse=None, *, builder=venv.EnvBuilder, run=subprocess.run):
    if sys.version_info < (3,11):raise ValueError("Python 3.11 or newer required; v2.16+ needs Pillow 13")
    destination=Path(destination).resolve()
    if destination.exists():raise ValueError("Destination already exists; choose a new directory")
    if wheel is not None:
        source=Path(wheel).resolve()
        if not source.is_file() or source.suffix.lower()!=".whl":raise ValueError("Wheel must be an existing .whl file")
    else:
        source=Path(__file__).resolve().parent
        if not (source/"pyproject.toml").is_file():raise ValueError("Install from a source checkout or specify --wheel")
    if wheelhouse is not None:
        wheelhouse=Path(wheelhouse).resolve()
        if not wheelhouse.is_dir() or wheel is None:raise ValueError("Offline install needs an existing wheelhouse and a local --wheel")
    destination.mkdir(parents=True,exist_ok=False)
    builder(with_pip=True).create(str(destination))
    python=destination/("Scripts/python.exe" if sys.platform=="win32" else "bin/python")
    spec=str(source)+("[vision]" if vision else "")
    command=[str(python),"-m","pip","install"]
    if wheelhouse is not None:command+=["--no-index","--find-links",str(wheelhouse)]
    command.append(spec)
    run(command,check=True)
    run([str(python),"-m","bytutti_design.distribution","doctor"],check=True)
    return destination/("Scripts/bytutti.exe" if sys.platform=="win32" else "bin/bytutti")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("destination",help="New directory for a dedicated virtual environment")
    p.add_argument("--wheel");p.add_argument("--vision",action="store_true")
    p.add_argument("--wheelhouse",help="Offline directory of all dependency wheels; requires --wheel")
    a=p.parse_args()
    try:
        result=install(a.destination,a.wheel,a.vision,a.wheelhouse)
        print("Installed. CLI:",result)
    except (ValueError,OSError,subprocess.CalledProcessError) as exc:
        p.exit(2,"Installation did not complete; no global changes made. Existing or partial destination is not removed automatically. "+str(exc)+"\n")

if __name__=="__main__":main()
