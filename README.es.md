# By Tutti Design Skills

**Skills para asistentes de IA y herramientas locales para personalización y preparación de impresión.**

[English](README.md) · [Inicio en cinco minutos](docs/quickstart.es.md) · [Tres demos](examples/demos/README.es.md) · [Licencia MIT](LICENSE) · [Plan de desarrollo](docs/roadmap.md)

Prepará una ilustración para DTF, trazá un SVG monocromo para vinil o generá una bandeja de cartulina. Conservá el original, inspeccioná el resultado y registrá qué falta probar en producción real.

![Restauración sintética: original, alfa sobre fondo oscuro de vista previa y blanco interior conservado](examples/demos/assets/restoration-preview.png)

## Elegí cómo usarlo

| Querés… | Empezá por… |
| --- | --- |
| Darle un flujo de diseño a tu asistente | Las 18 skills Markdown como guía; importá carpetas solo si tu plataforma lo admite |
| Procesar archivos localmente | Las herramientas Python: 24 comandos, incluidos restauración, SVG, empaques, ICC y revisión de fuentes |
| Ver un resultado primero | Las tres demos sintéticas, sin servicios de imágenes ni claves de API |

Son componentes separados: instalar las herramientas Python no activa skills en tu asistente. Las instrucciones de las skills están en español; la presentación, el inicio rápido, las demos y el anuncio están en español e inglés.

## Probalo

Requiere **Python 3.11+** con Pillow 13+ y fontTools 4.69.1+ (se instalan automáticamente). Cloná el repositorio, creá un entorno virtual e instalá desde esa copia. El [inicio rápido](docs/quickstart.es.md) tiene comandos para Windows, macOS y Linux.

```text
bytutti doctor
python scripts/run_public_demos.py demo-output
```

Ejecutá desde la raíz del proyecto con el entorno activo y elegí una carpeta de salida nueva. Resultado esperado: 18 skills válidas y tres demos con PASS. La instalación inicial necesita internet; las demos funcionan sin conexión.

La salida del comando y `checks.json` también enumeran las revisiones humanas pendientes por archivo. El PASS digital deja pendiente la evidencia física; la bandeja aún requiere un prototipo de cartulina y revisar corte/hendido.

Inspección local de fuentes: `bytutti font ./fuente-autorizada.ttf --text "Aída Ñ"`. Consultá el [preflight tipográfico](docs/font-preflight.md) y sus límites.

## Tres demos reproducibles

| Demo | Qué revisar |
| --- | --- |
| [Restaurar un PNG transparente](examples/demos/README.es.md#1-quitar-el-fondo) | El blanco exterior pasa a transparente y el blanco interior permanece opaco |
| [Trazar un SVG monocromo](examples/demos/README.es.md#2-svg-monocromo) | Dos contornos cerrados, incluido el hueco interior; lienzo proporcional de 60 × 45 mm |
| [Generar una bandeja abierta](examples/demos/README.es.md#3-bandeja-de-cartulina) | Bandeja nominal de 100 × 60 × 30 mm, cuatro pestañas y corte/doblez separados |

[Archivos sintéticos de entrada y salida](examples/demos/README.es.md). Los resultados de demostración no equivalen a aprobación de producción.

## Las 18 skills

| Skill | Especialidad |
| --- | --- |
| [bytutti-art-direction](skills/bytutti-art-direction/SKILL.md) | Dirección artística |
| [bytutti-creative-design](skills/bytutti-creative-design/SKILL.md) | Diseño creativo |
| [bytutti-image-generation](skills/bytutti-image-generation/SKILL.md) | Guía de generación de imágenes |
| [bytutti-image-restoration](skills/bytutti-image-restoration/SKILL.md) | Restauración y transparencia |
| [bytutti-print-ready](skills/bytutti-print-ready/SKILL.md) | Preparación para impresión |
| [bytutti-vector-laser](skills/bytutti-vector-laser/SKILL.md) | Vectores y láser |
| [bytutti-vinyl](skills/bytutti-vinyl/SKILL.md) | Vinil y materiales |
| [bytutti-mockups](skills/bytutti-mockups/SKILL.md) | Presentación de productos |
| [bytutti-brand-catalog](skills/bytutti-brand-catalog/SKILL.md) | Marca y catálogos |
| [bytutti-quality-control](skills/bytutti-quality-control/SKILL.md) | Control de calidad |
| [bytutti-design-memory](skills/bytutti-design-memory/SKILL.md) | Decisiones aprobadas |
| [bytutti-design-trends](skills/bytutti-design-trends/SKILL.md) | Investigación de referencias |
| [bytutti-typography](skills/bytutti-typography/SKILL.md) | Tipografía |
| [bytutti-color-management](skills/bytutti-color-management/SKILL.md) | Color y perfiles ICC |
| [bytutti-product-design](skills/bytutti-product-design/SKILL.md) | Medidas y adaptación a productos |
| [bytutti-pattern-design](skills/bytutti-pattern-design/SKILL.md) | Patrones y repeticiones |
| [bytutti-packaging](skills/bytutti-packaging/SKILL.md) | Empaques y troqueles |
| [bytutti-production-costs](skills/bytutti-production-costs/SKILL.md) | Costos y márgenes |

## Alcance y límites

- La restauración trabaja con fondo blanco conectado a bordes, máscaras, limpieza alfa controlada, recorte y escalado proporcional. Ampliar no recupera detalle nativo.
- La vectorización crea contornos monocromos siguiendo píxeles; no reconstruye curvas suaves, líneas centrales ni separa colores.
- El motor de empaques genera una bandeja abierta para pegar. Las medidas son nominales; no calcula espesor, kerf, tapa ni ranuras de cierre.
- Las herramientas ICC inspeccionan, asignan y convierten perfiles localmente. Coincidencia física de color, parámetros de máquina, ajuste del material y aprobación final requieren revisión y pruebas reales.
- Existen adaptadores remotos opcionales con consentimiento explícito. Las tres demos públicas no los usan. Las skills son instrucciones, no agentes autónomos instalados automáticamente.

Ver [raster](docs/local-raster.md), [vectores](docs/local-vector.md), [empaques](docs/parametric-packaging.md), [ICC](docs/color-management.md) y [auditoría](docs/audit-phase15.md).

## Documentación y comunidad

[Instalación](docs/install.md) · [Coordinador](docs/coordinator.md) · [Orquestación](docs/orchestration.md) · [Historial](CHANGELOG.md) · [Contribuir](CONTRIBUTING.md) · [Código de conducta](CODE_OF_CONDUCT.md)

Probá una demo y contanos sistema operativo, versión de Python, comando, resultado esperado y resultado obtenido en un [issue de GitHub](https://github.com/hazofeifa/by-tutti-design-skills/issues). Son bienvenidos ejemplos sintéticos, mejoras de documentación y traducciones. Compartí solo material que estés autorizado a publicar.

[Anuncio preparado en español](docs/launch-announcement.es.md) · [English announcement](docs/launch-announcement.md)

La licencia MIT cubre código e instrucciones, no las marcas de By Tutti, diseños de clientes u obras de terceros. El proyecto no certifica fabricación física.
