# Try By Tutti in five minutes

[Español](quickstart.es.md) · [Project](../README.md)

Choose one path. The 18 Markdown skills and the Python toolkit are separate components; installing one does not activate the other.

## Use the skills without Python

1. Open [art direction](../skills/bytutti-art-direction/SKILL.md) and the relevant specialist from the [18-skill library](../skills).
2. If your assistant supports skill folders, import them according to that platform's instructions. Otherwise, provide the SKILL.md as guidance. These instructions are in Spanish; the overview and demos are bilingual.
3. Supply your product, dimensions, technique and source file. Finish with [quality control](../skills/bytutti-quality-control/SKILL.md).

Example request: “Prepare this authorized illustration for a 10 cm wide DTF print. Preserve interior whites, report native PPI, and list checks still pending.” Results depend on the assistant's actual tools; importing instructions does not install an agent or unlock image generation.

## Run the local tools

Requires **Python 3.11+**, Git and an internet connection for initial installation of Pillow 13+ and fontTools 4.69.1+. The three demos then run offline without API keys. Start in a terminal:

```bash
git clone https://github.com/hazofeifa/by-tutti-design-skills.git
cd by-tutti-design-skills
python -m venv .venv
```

macOS/Linux (use `python3` above if `python` is unavailable):

```bash
.venv/bin/python -m pip install .
.venv/bin/bytutti doctor
.venv/bin/python scripts/run_public_demos.py demo-output
```

Windows PowerShell:

```powershell
.venv\Scripts\python.exe -m pip install .
.venv\Scripts\bytutti.exe doctor
.venv\Scripts\python.exe scripts/run_public_demos.py demo-output
```

Expected: doctor reports **18 skills** with `PASS`; the demo script reports `PASS` for three demos. Open `demo-output`: source PNG, restored transparent PNG, vector SVG, tray SVG, restoration preview and checks.json. Choose a **new output directory** for each run; existing outputs are protected. Run these commands from the repository root.

Read the command output or `demo-output/checks.json` for each file's `pending_human_checks` and original `tool_report`. Digital `PASS` leaves human review and physical evidence `PENDING`, with `production_approved: false`. The tray keeps `PROTOTYPE_REQUIRED`: confirm cut/score mapping and assemble a prototype on the intended cardstock.

For standalone demo commands, activate the environment first (`source .venv/bin/activate` on macOS/Linux or `.venv\Scripts\Activate.ps1` in PowerShell), or use the full executable paths above. PowerShell activation is optional; no execution-policy changes are needed when using full paths.

See [three demos](../examples/demos/README.md), [installation alternatives](install.md), [ICC workflow](color-management.md) and [known limits](../README.md#scope-and-limits). The package is not published on PyPI; install from the checkout or an official release wheel, not an assumed package-registry command.
