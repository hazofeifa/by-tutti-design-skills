# Probá By Tutti en cinco minutos

[English](quickstart.md) · [Proyecto](../README.es.md)

Elegí un camino: las 18 skills Markdown y las herramientas Python son componentes separados. Instalar uno no activa el otro.

## Usar las skills sin Python

1. Abrí [dirección artística](../skills/bytutti-art-direction/SKILL.md) y la especialidad pertinente de la [biblioteca de 18 skills](../skills).
2. Si tu asistente admite carpetas de skills, importalas siguiendo las instrucciones de esa plataforma. También podés proporcionarle el SKILL.md como guía. Las instrucciones están en español; la presentación y las demos son bilingües.
3. Indicá producto, medidas, técnica y archivo autorizado. Terminá con [control de calidad](../skills/bytutti-quality-control/SKILL.md).

Ejemplo: «Prepará esta ilustración autorizada para DTF de 10 cm de ancho. Conservá los blancos interiores, informá PPP nativo y enumerá las revisiones pendientes». El resultado depende de las herramientas reales del asistente: importar instrucciones no instala un agente ni habilita generación de imágenes.

## Ejecutar las herramientas locales

Requiere **Python 3.11+**, Git e internet para instalar inicialmente Pillow 13+ y fontTools 4.69.1+. Después, las tres demos funcionan sin conexión ni claves de API. Abrí una terminal:

```bash
git clone https://github.com/hazofeifa/by-tutti-design-skills.git
cd by-tutti-design-skills
python -m venv .venv
```

macOS/Linux (usá `python3` arriba si no existe `python`):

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

Resultado esperado: doctor muestra **18 skills** con `PASS`; el script confirma tres demos con `PASS`. Abrí `demo-output`: PNG original, PNG restaurado transparente, SVG vectorizado, SVG de bandeja, vista previa y checks.json. Elegí una **carpeta de salida nueva** cada vez; se protegen los archivos existentes. Ejecutá desde la raíz del repositorio.

Leé la salida del comando o `demo-output/checks.json`: cada archivo incluye `pending_human_checks` y el `tool_report` original. El `PASS` digital deja la revisión humana y la evidencia física en `PENDING`, con `production_approved: false`. La bandeja conserva `PROTOTYPE_REQUIRED`: confirmá corte/hendido y armá un prototipo con la cartulina prevista.

Para usar los comandos individuales de las demos, activá el entorno (`source .venv/bin/activate` en macOS/Linux o `.venv\Scripts\Activate.ps1` en PowerShell), o empleá las rutas completas anteriores. No necesitás activar PowerShell ni cambiar su política de ejecución si usás rutas completas.

Seguí con las [tres demos](../examples/demos/README.es.md), [otras formas de instalación](install.md), [flujo ICC](color-management.md) y [límites](../README.es.md#alcance-y-límites). El paquete no está publicado en PyPI: instalalo desde el repositorio o un wheel oficial, sin asumir un comando de registro de paquetes.
