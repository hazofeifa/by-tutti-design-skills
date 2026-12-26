# Install and distribution / Instalación y distribución (v2.17)

By Tutti provides **two separate installable components**: Markdown skill folders for a compatible assistant, and a Python wheel for the technical toolkit. Installing the wheel does not create an agent in ChatGPT, register a skill on any platform, or activate remote generation. A packaged profile and instructions are available for manual import.

By Tutti ofrece **dos componentes independientes**: las carpetas Markdown para asistentes compatibles y un wheel Python para herramientas locales. Instalar el wheel no crea automáticamente un agente ni activa generación remota.

## Python toolkit / Herramientas Python

Requires Python 3.11 or newer with Pillow 13+ and fontTools 4.69.1+ (installed as package dependencies). Starting with v2.16.0, Python 3.10 is no longer supported because the security dependency floor is Pillow 13. Upgrade Python and recreate the environment before installing. macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install /path/to/by_tutti_design_skills-2.17.0-py3-none-any.whl
bytutti doctor
bytutti --version
```

Windows PowerShell (no activation required):

```powershell
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install C:\path\to\by_tutti_design_skills-2.17.0-py3-none-any.whl
.venv\Scripts\bytutti.exe doctor
```

From a clone: use `python -m pip install .` inside a virtual environment. Do not use administrator privileges or global Python installs. To enable optional remote SDK, install `.[vision]` from checkout or append `[vision]` to the quoted wheel path. Tesseract OCR is a separate optional system dependency; install relevant language packs yourself. No API access or credentials are included.

### Installer / Instalador multiplataforma

Download `install.py` and the wheel together, verify checksums and use Python:

```bash
python install.py ./bytutti-env --wheel by_tutti_design_skills-2.17.0-py3-none-any.whl
```

Add `--vision` if you want the optional OpenAI SDK. For offline setup, provide `--wheelhouse /path/to/wheels` containing all dependency wheels appropriate to your Python/OS. The script creates a new isolated environment, refuses an existing destination, invokes pip and the doctor command, and prints the executable location (bin/bytutti or Scripts/bytutti.exe). It does not modify PATH or system settings. A failed install may leave a partial new folder; it is not deleted automatically.

## Single command / Comando unificado

| Subcommand | Utility |
|---|---|
| print | print_calculator |
| image | image_inspector |
| alpha | alpha_checker |
| compare | design_compare |
| svg | svg_validator |
| material | material_optimizer |
| cost | cost_calculator |
| validate | skill_validator |
| workflow | design_workflow |
| evaluate | design_evaluation |
| inspect | visual_inspector |
| review | visual_review |
| creative | creative_engine |
| identity | design_identity |
| orchestrate | orchestrator |
| memory | design_memory |
| critique | advanced_critique |
| route | skill_router |

Examples:

```bash
bytutti print --width-cm 20 --height-cm 12.5 --ppi 300
bytutti workflow path/to/brief.json --run
bytutti creative plan path/to/creative-brief.json
bytutti evaluate profiles
bytutti inspect artwork.png --ocr --expected-text Ada
bytutti orchestrate --help
bytutti memory --help
bytutti critique --help
bytutti route --help
bytutti commands
```

Use `bytutti <subcommand> --help` for flags. Existing `python -m tools...` commands work inside the source checkout. In an installed wheel, use `python -m bytutti_design.distribution` (or the executable). Tools operate on explicit local files; the input validation, status codes, and external consent requirements remain unchanged.

## Skills and profile / Skills y perfil

```bash
bytutti bundle By_Tutti_Skills_2.12.0.zip --individual-dir individual
bytutti export-skills my-export
bytutti agent
```

The complete ZIP contains 18 directories under `skills/`, their references, license, agent instructions/profile and a per-file SHA-256 manifest. The individual ZIPs each have a single top-level skill directory containing SKILL.md, references and license. Extract or import them using your assistant's supported mechanism; not all platforms accept ZIP directly or support executing the CLI.

`bytutti agent --profile private-profile.json` validates a local JSON profile and emits instructions plus the skill list. The profile suggests a style and 300 PPI default. It does not override the current brief or automatically configure the technical tools, and cannot disable consent or physical review. Keep private profile files outside the public repository.

## Release artifacts / Entregables

- `by_tutti_design_skills-2.17.0-py3-none-any.whl`: platform-independent Python package; its dependencies may have platform-specific wheels.
- `By_Tutti_Skills_2.12.0.zip`: complete skill library.
- `By_Tutti_Individual_Skills_2.12.0.zip`: 18 individual importable ZIPs.
- `install.py`: optional cross-platform environment installer.
- `SHA256SUMS.txt`: checksum list for release files, plus separate MIT license.

Validate downloaded artifacts before installation. From a source checkout with Python build dependencies and Pillow installed:

```bash
python -m pip install . wheel "setuptools>=68"
python -m unittest discover -s tests -v
python scripts/build_release.py dist/release
```

The builder requires a new directory and performs no publication. Wheel build is local with no build isolation or dependency download; package metadata is derived from tools/_version.py. The skill ZIPs have stable timestamps, sorted entries and explicit license; byte reproducibility is expected for the same Python/zlib version. A release tag must match the code version. The GitHub Actions CI matrix targets Ubuntu, macOS and Windows with Python 3.11, 3.12, 3.13 (nine combinations). A separate tagged release workflow builds and tests before publishing versioned assets to GitHub Releases; it does not overwrite existing assets. Workflows use only repository read permission for CI and package build, and contents write only in the release publishing job. See [GitHub Python CI](https://docs.github.com/en/actions/tutorials/build-and-test-code/python).

Local development validated the wheel installed in a dedicated Linux virtual environment with access to the preinstalled Pillow dependency, independent working directory, all 18 skill resources, unified CLI dispatch and bundled archives. macOS/Windows execution depends on the CI matrix; do not claim it passed unless actual runs were observed.
## Local environment maintenance

If an editable install fails to import while source commands work, inspect Python's verbose startup for skipped hidden `.pth` files. Install the built wheel into a fresh environment instead of relying on editable import hooks. Recreate test environments rather than retaining stale package resources. Back up untracked local copies before removing them from the checkout. Release building now verifies that wheel skill resources exactly match the source library and refuses stale/extra data.
