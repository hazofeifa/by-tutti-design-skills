# By Tutti – Skills de Diseño Gráfico

Biblioteca abierta de instrucciones modulares de IA para diseño gráfico profesional, personalización de productos y producción impresa.

[English](README.md) · [Contribuir](CONTRIBUTING.md) · [Licencia MIT](LICENSE)

## Skills disponibles (18)

| Skill | Propósito |
| --- | --- |
| [`bytutti-art-direction`](skills/bytutti-art-direction/SKILL.md) | Dirección artística y coordinación |
| [`bytutti-creative-design`](skills/bytutti-creative-design/SKILL.md) | Composición, color, tipografía e ilustración |
| [`bytutti-image-generation`](skills/bytutti-image-generation/SKILL.md) | Generación y edición de imágenes |
| [`bytutti-image-restoration`](skills/bytutti-image-restoration/SKILL.md) | Restauración, fondos y bordes |
| [`bytutti-print-ready`](skills/bytutti-print-ready/SKILL.md) | Preimpresión: DTF, DTF UV, sublimación y papel |
| [`bytutti-vector-laser`](skills/bytutti-vector-laser/SKILL.md) | Vectores para corte y grabado láser |
| [`bytutti-vinyl`](skills/bytutti-vinyl/SKILL.md) | Corte y aprovechamiento de vinil |
| [`bytutti-mockups`](skills/bytutti-mockups/SKILL.md) | Mockups y presentación comercial |
| [`bytutti-brand-catalog`](skills/bytutti-brand-catalog/SKILL.md) | Identidad visual y catálogos |
| [`bytutti-quality-control`](skills/bytutti-quality-control/SKILL.md) | Control de calidad visual y técnico |
| [`bytutti-design-memory`](skills/bytutti-design-memory/SKILL.md) | Aprendizajes y decisiones de diseño |
| [`bytutti-design-trends`](skills/bytutti-design-trends/SKILL.md) | Investigación de tendencias |
| [`bytutti-typography`](skills/bytutti-typography/SKILL.md) | Tipografía, lettering y texto editable |
| [`bytutti-color-management`](skills/bytutti-color-management/SKILL.md) | Gestión del color, perfiles y pruebas cromáticas |
| [`bytutti-product-design`](skills/bytutti-product-design/SKILL.md) | Adaptación a productos físicos y área imprimible |
| [`bytutti-pattern-design`](skills/bytutti-pattern-design/SKILL.md) | Composiciones decorativas y patrones repetibles |
| [`bytutti-packaging`](skills/bytutti-packaging/SKILL.md) | Empaques, troqueles y verificación de armado |
| [`bytutti-production-costs`](skills/bytutti-production-costs/SKILL.md) | Costos por lote, mano de obra, recargo y margen |

## Versión 1.1: flujos orientados a producción

Cada skill incluye entradas, procedimiento y criterios de aceptación. Las referencias se consultan cuando hacen falta para cálculos, controles y decisiones. Ver [casos de aceptación](tests/acceptance-cases.md): son escenarios de evaluación, no pruebas de producción ya realizadas.

## Versión 1.2: herramientas técnicas ejecutables

Ocho comandos Python para inspección raster, análisis de alfa y posibles residuos, comparación de imágenes, cálculo de impresión, prechequeo SVG, distribución rectangular, costos y validación de skills. Consultar [herramientas técnicas](docs/tools.md) para instalación, ejemplos, límites y pruebas. La ejecución no demuestra aptitud física de producción.

## Versión 1.3: seis nuevas especializaciones

Tipografía, gestión del color, adaptación de productos físicos, patrones, empaques y costos de producción amplían las 12 skills originales. Cada módulo incorpora referencias y dirección artística las selecciona cuando corresponde. Ver [flujos combinados](docs/workflows.md) para ejemplos ficticios.

## Versión 2.0: sistema integral de diseño

Un coordinador local selecciona las instrucciones pertinentes de las 18 skills y ejecuta de forma opcional las ocho herramientas existentes, con evidencia, estados y pendientes de revisión. Consultar [la guía del coordinador](docs/coordinator.md) y tres briefs ficticios ejecutables. Es un comando determinista, no un agente conversacional instalado.

## Versión 2.1: evaluación y mejora continua

Evaluador basado en evidencia con 17 perfiles combinables, 19 criterios, 12 casos ficticios, detección de regresiones y validación de correcciones con alcance. Ver [guía de evaluación](docs/evaluation.md). No inspecciona arte por sí mismo ni autentica observaciones; la aprobación física permanece separada.

## Versión 2.2: inteligencia visual

Mediciones de composición, OCR opcional, paquetes de revisión multimodal, tres perfiles estéticos e integración OpenAI opcional con consentimiento explícito. Ver [inteligencia visual](docs/visual-review.md). Las sugerencias requieren comprobación; no generan imágenes ni certifican producción.

## Versión 2.3: motor creativo

Briefs estructurados, tres propuestas compositivas, generación opcional, edición raster protegida, adaptación proporcional y auditoría técnica integrada. Ver [motor creativo](docs/creative-engine.md). No aprueba arte ni producción automáticamente.

## Versión 2.4: distribución e instalación

Instalar herramientas Python mediante pip o el instalador multiplataforma; importar las skills empaquetadas por separado. El comando `bytutti` reúne las 13 herramientas, exporta las 18 skills y genera ZIP reproducibles. Ver [instalación y releases](docs/install.md).

## Versión 2.5: orquestación inteligente

La herramienta 14, `bytutti orchestrate`, crea un grafo dinámico, comparte contexto y contratos, rechaza recepciones obsoletas, coordina correcciones acotadas, registra evidencia técnica y exige revisión final manual. Ver [orquestación](docs/orchestration.md). No ejecuta agentes autónomos ni aprueba producción.

## Versión 2.6: memoria evolutiva

La herramienta 15, `bytutti memory`, guarda decisiones aprobadas en SQLite privado, recupera reglas según alcance, detecta conflictos e integra la memoria al orquestador sin alterar el brief. Ver [guía de memoria](docs/memory.md). No entrena modelos ni sincroniza chats automáticamente.

## Versión 2.7: evaluación visual avanzada

La herramienta 16, `bytutti critique`, vincula controles medibles y rúbrica artística manual al archivo exacto, detecta modificaciones fuera de zonas permitidas y compara regresiones y métricas. Ver [guía de evaluación](docs/advanced-critique.md). No automatiza el juicio estético ni aprueba producción.

## Versión 2.8: activación inteligente

La herramienta 17, `bytutti route`, propone rutas de especialistas según la intención del pedido en español o inglés. Las 18 skills contienen disparadores naturales; un asistente compatible debe interpretar el contexto y activar solo las necesarias. Ver [activación automática](docs/skill-activation.md).

## Versión 2.9: validación de intención

Distingue revisión sin cambios, tutorial, rendimiento de material, cotización, corrección localizada, creación y continuidad. Incluye 59 casos ficticios de regresión; no equivale a una tasa de precisión del asistente. Ver [activación y pruebas](docs/skill-activation.md).

## Versión 2.10: aprendizaje continuo con evidencia

La extensión privada de memoria registra observaciones, distingue correcciones puntuales de preferencias duraderas, detecta contradicciones y propone reglas con evidencia de pedidos distintos. Solo una aprobación explícita habilita su uso. Ver [flujo de aprendizaje](docs/memory.md).

## Uso

1. Cloná o descargá el repositorio.
2. Importá las carpetas seleccionadas de `skills/` si tu asistente admite skills. Consultá las instrucciones de la plataforma. También podés proporcionar el SKILL.md como guía de trabajo.
3. Comenzá por dirección artística; seleccioná las skills de la técnica correspondiente y finalizá con control de calidad.
4. Indicá producto, medidas, técnica, referencias y formato de entrega.

Las skills son instrucciones de trabajo; las herramientas opcionales apoyan verificaciones digitales. No constituyen un motor de imágenes ni un agente instalado. La compatibilidad depende de la plataforma. No reemplazan pruebas físicas ni revisión humana.

[Ejemplo ficticio de preparación para impresión](examples/print-workflow.md).

## Comunidad y privacidad

Aceptamos mejoras, traducciones, reportes y pull requests. No publiques datos de clientes, archivos exclusivos, precios internos, credenciales ni imágenes sin autorización.

La licencia MIT cubre las instrucciones y el código del proyecto, no los derechos de marca, logotipos ni obras de terceros.


## Versión 2.11: identidad visual reutilizable
La herramienta 18, `bytutti identity`, propone seis perfiles, valida perfiles locales privados, orienta sobre contraste y audita la consistencia declarada de colecciones. Conserva el brief y protege las ediciones puntuales. Ver [guía de identidad](docs/identity.md). Los perfiles son propuestas genéricas, no identidad oficial ni aprobación de producción.

## Versión 2.12: activación contextual e integridad

La fase 11 separa ausencia de fondo y rechazo de técnica, reconoce troqueles y composiciones, distingue tutoriales y exportaciones, y evita activar diseño durante mantenimiento del repositorio. La traza explica las técnicas detectadas, rechazadas y heredadas. El validador exige las 18 skills esperadas. El banco ficticio se amplía a 94 casos; ver [activación y pruebas](docs/skill-activation.md). No equivale a un modelo semántico ni a agentes autónomos.

## Fase 12 — v2.13.0

Motor raster local: `bytutti restore original.png salida.png --remove-background --crop`. Conserva el original e informa PPI efectivo. Consultar [máscaras, opciones y limitaciones](docs/local-raster.md). Se mantienen las 18 skills y se añade el comando 19.

## Fase 13 — v2.14.0

Vectorización monocroma local: `bytutti vectorize original.png contorno.svg --width-mm 100`. Simplificación conservadora: `bytutti svg-optimize original.svg optimizado.svg`. Conserva originales, huecos y proporciones físicas. Mantiene 18 skills y amplía a 21 comandos. Ver [alcance, pruebas y limitaciones de fabricación](docs/local-vector.md).
## Integración del coordinador — v2.14.1

Ejecutar restauración → vectorización → optimización mediante `bytutti workflow job.json --run --process`. Después se verifican los archivos generados; planificar o revisar sin `--process` no escribe archivos. Ver [esquema y límites](docs/local-processing.md). Mantiene 18 skills y 21 comandos.
## Fase 14 — v2.15.0

Generar una bandeja abierta de cartulina: `bytutti packaging bandeja.svg --width-mm 100 --depth-mm 60 --height-mm 30 --tab-mm 15`. Cuatro pestañas y grupos separados de corte/doblez, con ejecución explícita desde el coordinador. Mantiene 18 skills y amplía a 22 comandos. Ver [parámetros y límites del prototipo](docs/parametric-packaging.md).
## Fase 15 — v2.16.0

Inspección ICC, asignación explícita y conversión local con LittleCMS mediante `bytutti color`, integrada al coordinador. Manejo nativo RGB/RGBA/CMYK/LAB; conserva 18 skills y amplía a 23 comandos. Ver [uso y límites de color](docs/color-management.md) y la [auditoría de fallos](docs/audit-phase15.md).

Compatibilidad: v2.16.0 requiere Python 3.11+ y Pillow 13+. Actualizar los entornos con Python 3.10 antes de instalar.
