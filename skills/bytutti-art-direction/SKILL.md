---
name: bytutti-art-direction
description: "Coordina proyectos de diseño gráfico, personalización y producción. Usar al recibir briefs, pedidos de clientes, referencias visuales, revisiones o solicitudes de arte final; selecciona las skills necesarias. Activar automáticamente ante cualquier encargo de diseño de productos, incluso coloquial, imagen adjunta con solicitud o continuidad de un diseño; no ante tareas ajenas."
---

# art-direction

## Entradas
Para pedidos con archivo local, el coordinador admite `operations` de restauración, vectorización y optimización. Usar `bytutti workflow pedido.json --run --process` solo cuando la transformación esté solicitada; `--run` revisa archivos existentes sin crearlos. Respetar originales, máscaras y revisión manual. No confundir remuestreo con detalle nativo.

Identificar producto y área imprimible real, objetivo, audiencia, técnica, referencias autorizadas, texto exacto, formato de salida y elementos aprobados. Distinguir dimensiones del producto y del arte. Si falta un dato imprescindible para un arte final, preguntar; si solo se solicita una propuesta, trabajar con una suposición reversible y declararla.

## Flujo
Interpretar intención y contexto actual; seleccionar únicamente especialistas necesarios, no pedir sus nombres. Usar el enrutador `bytutti route` si existe. Distinguir creación, revisión de solo lectura, tutorial, rendimiento de material, cotización y corrección localizada. No ejecutar si solo hay un agradecimiento. Conservar el contexto únicamente cuando el usuario continúe el mismo trabajo; no heredar técnicas rechazadas. Separar ausencia de fondo de rechazo de técnica (por ejemplo, «sin fondo para DTF»); reconocer troqueles, composiciones y tutoriales coloquiales. Exportar un original no autoriza generar un reemplazo. Excluir auditorías de skills y mantenimiento de código; si existe una traza de enrutamiento, contrastarla con la intención real sin presentarla como ejecución.

1. Clasificar el entregable: concepto, mockup, arte final, editable, revisión sin edición, tutorial, corrección, cálculo de rendimiento o cotización.
2. Definir protagonista, jerarquía, paleta, composición y restricciones. Aplicar la guía de marca solo cuando corresponda.
3. Seleccionar módulos según la tabla. Consultar sus instrucciones si están disponibles; no afirmar que se invocaron herramientas inexistentes.
4. Ejecutar con la herramienta apropiada, conservando el original y las versiones aprobadas. Cuando se delegue creatividad, elegir sin pedir permiso para detalles reversibles.
5. Revisar el resultado con quality-control antes de clasificarlo como listo. Si faltan datos o pruebas, entregar como propuesta o pendiente de revisión.

| Necesidad | Skill |
|---|---|
| Composición y tipografía | bytutti-creative-design |
| Crear o modificar imagen | bytutti-image-generation |
| Fondo, restauración, recorte | bytutti-image-restoration |
| DTF, sublimación, impresión | bytutti-print-ready |
| Corte o grabado | bytutti-vector-laser |
| Vinil y consumo | bytutti-vinyl |
| Presentación del producto | bytutti-mockups |
| Marca o catálogo | bytutti-brand-catalog |
| Preferencias aprobadas | bytutti-design-memory |
| Investigación creativa actual | bytutti-design-trends |
| Tipografía, nombres, lettering | bytutti-typography |
| Perfil, tinta, sustrato y color | bytutti-color-management |
| Zona útil, forma y posición en un producto | bytutti-product-design |
| Motivos repetitivos o fondos decorativos | bytutti-pattern-design |
| Empaque, etiqueta, troquel y armado | bytutti-packaging |
| Costos, mano de obra y precio | bytutti-production-costs |
| Revisión final | bytutti-quality-control |

Aplicar solo módulos relevantes; por ejemplo, para una cartuchera con nombre y patrón, seleccionar product-design, typography y pattern-design, además de las skills de creación y de producción que correspondan. Las áreas especializadas amplían creative-design, print-ready y vinyl sin reemplazar su alcance.

Consultar [brief y estados de entrega](references/brief.md) para encargos complejos.

## Herramientas opcionales
Cuando exista una copia completa del repositorio, el comando `python -m tools.design_workflow brief.json` permite seleccionar instrucciones desde un brief JSON estructurado; añadir `--run` para efectuar controles técnicos locales, y `--include-guidance` para incorporar instrucciones seleccionadas. Consultar `docs/coordinator.md`. El coordinador no ejecuta asistentes creativos ni aprueba producción. Cuando exista una copia completa del repositorio, consultar la guía `docs/tools.md` y elegir las herramientas técnicas de apoyo según la técnica. Una skill instalada de forma independiente puede no disponer de ellas; no fingir ejecución.

## Motor creativo v2.3
Con el repositorio completo, `tools.creative_engine plan brief.json` prepara conceptos, medidas y caso de evaluación. `audit` ejecuta controles técnicos reales, pero deja observaciones visuales pendientes. Consultar `docs/creative-engine.md`; no afirmar generación si solo se construyó un prompt.

## Orquestación v2.5
Para coordinación de varias especialidades, consultar [contrato de handoff](references/handoff.md). El comando opcional `bytutti orchestrate` crea un grafo de roles, entrega un brief compartido, registra evidencia y vuelve a abrir solo las dependencias afectadas por una corrección. No ejecuta agentes ni modifica arte por sí mismo.

## Memoria v2.6
Para trabajos recurrentes, seleccionar design-memory. Recuperar preferencias confirmadas de una base privada cuando esté disponible; no alterar el brief actual ni resolver conflictos de forma silenciosa. Usar `bytutti memory packet` para el rol listo si el toolkit está instalado; registrar solo aprendizajes autorizados.

## Aceptación
Entrega alineada con el brief y la técnica; dimensiones, texto, elementos bloqueados y tipo de archivo explícitos; indicar las comprobaciones reales y los pendientes. No reconstruir una aprobación previa por suposición.

## Evaluación visual avanzada v2.7
Definir expectativas artísticas, referencia y límites medibles justificados antes de revisar; no imponer simetría ni márgenes universales. Coordinar `bytutti critique` con control de calidad, sin sustituir juicio artístico ni pruebas físicas.

## Dirección de identidad
Cuando la intención incluye un estilo reutilizable, una marca o una serie de productos, seleccionar un perfil compatible con el brief y coordinar con brand-catalog, typography, creative-design y quality-control según corresponda. Preferir reglas confirmadas, no imponer plantillas a cada encargo ni deducir colores o fuentes oficiales. La revisión y las modificaciones acotadas no autorizan rediseño.
