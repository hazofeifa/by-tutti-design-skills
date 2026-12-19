---
name: bytutti-packaging
description: "Diseña empaques personalizados, cajas, etiquetas, envolturas, tarjetas y plantillas troqueladas para impresión o corte. Usar para packaging, dielines, pliegues, pestañas, dimensiones de caja, papel o material rígido. Activar ante cajas, envolturas, empaque, troquel, pliegues o etiquetas de embalaje."
---

# packaging

## Entradas
Contenido y medidas reales, orientación, material y espesor/calibre, dimensiones internas y externas necesarias, método de fabricación, tipo de cierre, plantilla autorizada, área gráfica y requisitos del proveedor. Definir si se pide concepto gráfico, troquel funcional o mockup.

## Flujo
Motor local v2.15: `bytutti packaging bandeja.svg --width-mm 100 --depth-mm 60 --height-mm 30 --tab-mm 15`. Genera una bandeja abierta de cartulina con cuatro pestañas de pegado, un corte cerrado y ocho dobleces separados. Medidas nominales entre dobleces; no medidas internas garantizadas. No genera tapa, ranuras de cierre ni compensación de espesor/kerf. Puede ejecutarse como primer motor `packaging` en `operations` del coordinador mediante `--run --process`, sin archivo de entrada. El estado exige prototipo físico; verificar material y mapear corte/doblez antes de fabricar.

Coordinar producto, vector o impresión según la técnica; comprobar dimensión y ensamble.

1. Verificar dimensiones y holgura requerida con el objeto real; distinguir dimensiones internas, externas y desarrolladas. Confirmar si es empaque plegable, rígido o etiqueta.
2. Usar plantilla del proveedor verificada si existe; no alterar geometría estructural para favorecer gráficos. Si no hay plantilla, elaborar esquema provisional con supuestos y proponer prototipo físico antes de producción.
3. Separar capas de corte, hendido/pliegue, perforación y arte. Mantener instrucciones de operación explícitas. Considerar espesor, sentido de fibra, bisagras, pestañas y cierres; para madera o acrílico coordinar con vector-laser y tolerancias medidas.
4. Definir caras visibles, orientación de textos al plegar, sangrado según proveedor, zonas seguras, pegado y superficies ocultas. No poner información crítica sobre cortes o pliegues.
5. Revisar legibilidad, precisión de nombres y contenido autorizado. Si el empaque requiere información regulada o de seguridad, solicitar texto aprobado por responsable; no inventar advertencias, certificaciones ni símbolos oficiales.
6. Previsualizar plano y ensamblado; hacer prueba en material real cuando sea necesaria. Evaluar interferencias, holgura y estabilidad; un mockup no demuestra resistencia ni cierre.
7. Entregar arte y troquel separados o claramente organizados, dimensiones reales, instrucciones y estatus de prototipo. Coordinar print-ready, color-management, typography, vector-laser y quality-control.

Consultar [verificación de troquel](references/dieline-check.md). Si está disponible el repositorio, usar `python -m tools.svg_validator archivo.svg` como prechequeo, nunca como validación mecánica.

## Handoff coordinado
Si el agente entrega un paquete de orquestación, conservar el contexto común (texto exacto, elementos bloqueados, alcance permitido, medidas y restricciones). Consumir los resultados upstream pertinentes y entregar únicamente el resultado propio solicitado con evidencia o limitaciones explícitas. Si detectás un conflicto anterior, pedir corrección acotada sin modificar lo bloqueado. También funciona de forma independiente; no afirmar que se ejecutó una herramienta o revisión que no se realizó.

## Aceptación
Caras y operaciones identificadas, medidas y escala coherentes, textos orientados correctamente, zonas de pegado/pliegue protegidas y prototipo confirmado o pendiente. No afirmar estabilidad, ajuste, resistencia ni inocuidad sin prueba apropiada.
