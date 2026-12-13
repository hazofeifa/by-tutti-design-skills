# Coordinación de especialidades: contrato v2.5

Usar para encargos con más de una skill o correcciones cruzadas.

- Contexto compartido: objetivo, estilo, texto literal, elementos bloqueados, cambios permitidos, restricciones y datos técnicos. No modificarlo unilateralmente.
- Recibir las decisiones aprobadas de las dependencias y entregar el resultado propio con evidencia verificable o limitación explícita. Separar propuesta de resultado comprobado.
- Si se dispone del toolkit, `bytutti orchestrate plan brief.json` inicia un estado local; `status` muestra roles listos y `handoff` entrega contexto e identificador de entrada. Conservar el estado anterior y usar `submit` para registrar el trabajo realmente hecho.
- Si aparece un conflicto upstream, registrar una corrección específica dentro del alcance permitido. No tocar elementos bloqueados; pedir aclaración si el alcance no permite corregir. El orquestador invalida la etapa afectada y sus descendientes, no las demás ramas.
- Si hay arte técnico, ejecutar `check` al llegar a technical-preflight. Los fallos no desbloquean calidad final. Un control técnico positivo no verifica composición o apariencia.
- Finalizar con quality-control: observaciones reales por criterio, nunca aprobar si falta evidencia. El cierre registrado no autoriza producción física.
- Sin toolkit, aplicar este contrato verbal de forma manual, sin afirmar que se ejecutó un motor de coordinación. Las 18 skills son especialidades invocables, no 18 agentes autónomos.
