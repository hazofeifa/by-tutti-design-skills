# Tres demos locales

[English](README.md) · [Inicio rápido](../../docs/quickstart.es.md) · [Proyecto](../../README.es.md)

Usan figuras geométricas sintéticas, no diseños de clientes. Instalá las herramientas y activá el entorno siguiendo el inicio rápido. Ejecutá desde la raíz del repositorio:

```bash
python scripts/run_public_demos.py demo-output
```

Resultado esperado: `{"status": "PASS", "demos": 3, ...}`. Crea una carpeta **nueva**; para repetir elegí otro nombre. Genera original, resultados, vista previa y checks.json localmente. Sin claves de API, modelos, llamadas externas de imágenes ni servicios pagos. La instalación inicial sí puede descargar dependencias.

`PASS` cubre únicamente las comprobaciones digitales enumeradas. La salida del comando y `demo-output/checks.json` incluyen las mismas entradas `results`, una por archivo: comprobaciones aprobadas (`checks`), revisiones humanas pendientes (`pending_human_checks`) e informe original completo (`tool_report`). `human_review` y `physical_evidence` siguen en `PENDING`; `production_approved` permanece en `false` tanto en el resumen como por archivo. Entregá este informe junto con los archivos generados.

| Archivo | Comprobaciones digitales aprobadas | Qué falta revisar (revisión humana y evidencia física pendientes) |
| --- | --- | --- |
| `restored.png` | Blanco interior conservado; alfa real | Revisar transparencia sobre fondos contrastantes, elegir medidas de impresión, revisar PPP de origen y probar una impresión |
| `contour.svg` | Dos contornos; escala física | Revisar hueco, topología y lienzo de 60 × 45 mm en el programa de corte; elegir ajustes y probar un corte |
| `tray.svg` | Medidas de lámina; ocho dobleces | Confirmar corte frente a hendido en el programa receptor; fabricar y armar un prototipo con la cartulina prevista |

Para los comandos individuales, creá una carpeta nueva `manual-demo` en la raíz y copiá allí `examples/demos/assets/source.png`. No ejecutés el script completo en esa carpeta. El script usa `demo-output` y estos comandos usan `manual-demo`, para poder probar ambos sin sobrescribir archivos.

## 1. Quitar el fondo

```bash
bytutti restore manual-demo/source.png manual-demo/restored.png --remove-background --crop
```

![Original y resultado con blanco interior conservado](assets/restoration-preview.png)

Compará [source.png](assets/source.png) y [restored.png](assets/restored.png): el blanco exterior se vuelve transparente y el disco blanco dentro de la figura permanece opaco. El resultado recortado mide 185 × 145 px. El panel oscuro es un fondo de vista previa, no está pintado dentro del PNG transparente. Esta figura demuestra conectividad del fondo; no promete eliminar el fondo de cualquier fotografía. Sin medidas físicas no se afirma un PPP nativo.

## 2. SVG monocromo

```bash
bytutti vectorize manual-demo/source.png manual-demo/contour.svg --width-mm 60 --mode dark --threshold 128
```

![Contornos editables con hueco interior](assets/contour.svg)

Abrí [contour.svg](assets/contour.svg): dos contornos cerrados conservan el hueco; el lienzo original completo mide 60 × 45 mm. Sigue bordes de píxeles, sin reconstruir curvas suaves. El modo oscuro excluye intencionalmente el disco blanco. El modo alfa sobre este original completamente opaco trazaría todo el lienzo. Revisá escala y detalles en el programa de corte antes de fabricar.

## 3. Bandeja de cartulina

```bash
bytutti packaging manual-demo/tray.svg --width-mm 100 --depth-mm 60 --height-mm 30 --tab-mm 15
```

![Troquel abierto con corte rojo y dobleces azules](assets/tray.svg)

Abrí [tray.svg](assets/tray.svg): base nominal de 100 × 60 mm, altura de 30 mm y cuatro pestañas de pegado de 15 mm. La lámina desarrollada mide 170 × 130 mm con márgenes predeterminados. Tiene un corte cerrado rojo y ocho líneas azules discontinuas de doblez, en grupos separados. `PROTOTYPE_REQUIRED` significa que falta el prototipo, no que falló el comando. Asigná corte y hendido explícitamente; no mandés todas las líneas como corte. No incluye tapa, ranuras de cierre, espesor ni compensación de kerf. Probá el armado con la cartulina real antes de producir un lote.

El comando individual `bytutti packaging` imprime `PROTOTYPE_REQUIRED` en su salida JSON. En la demo completa, abrí `demo-output/checks.json`, buscá la entrada de `tray.svg` en `results` y leé `tool_report.status`: conserva ese requisito aunque el estado general sea `PASS`. Al lado, `pending_human_checks` enumera la revisión de corte/hendido y el prototipo físico pendiente. El [ejemplo guardado](assets/checks.json) tiene la misma estructura.

## Contanos el resultado

Las [comprobaciones automáticas esperadas](assets/checks.json) verifican solo las propiedades digitales enumeradas. En un [issue](https://github.com/hazofeifa/by-tutti-design-skills/issues), indicá demo, sistema/Python, comando, resultado esperado y obtenido. No adjuntés archivos de clientes sin autorización. Las demos no certifican calidad de impresión/corte físico ni ajuste real del producto.
