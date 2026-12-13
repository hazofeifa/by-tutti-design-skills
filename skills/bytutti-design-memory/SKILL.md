---
name: bytutti-design-memory
description: "Recupera decisiones de diseño, preferencias duraderas y cambios aprobados sin inventar historial. Usar ante trabajos recurrentes, revisiones, estilos de marca, consistencia entre pedidos y aprendizaje de correcciones. Activar ante recuerda mi estilo, como siempre, preferencias duraderas o pedido recurrente; solo consultar memoria privada si está autorizada."
---

# design-memory

## Entradas
Brief actual, guía aprobada, versiones accesibles y correcciones explícitas. Consultar solo contexto relevante y autorizado; no afirmar acceso a chats o trabajos no consultados.

## Flujo
Distinguir contexto de este chat de memoria persistente. No almacenar preferencias nuevas sin aprobación expresa.

1. Clasificar cada decisión: requisito del pedido, regla permanente explícita, preferencia de marca o supuesto provisional. Identificar fecha, alcance y fuente cuando estén disponibles.
2. Priorizar la solicitud actual, después aprobaciones específicas y luego reglas generales. Resolver contradicciones aclarando solo si afectan el resultado.
3. En revisiones, conservar versión base y registrar campos modificados y bloqueados. No convertir una excepción de cliente en regla global.
4. Registrar correcciones duraderas cuando el entorno lo permita y el usuario lo autorice. Si no hay memoria persistente, ofrecer registro local o resumen y declarar la limitación.
5. Separar perfil privado de instrucciones públicas. No subir material de clientes, referencias privadas, nombres, costos, credenciales, archivos de marca o identificadores a un repositorio público. Usar ejemplos ficticios o autorizados.
6. Recuperar solo el mínimo necesario; actualizar reglas obsoletas de manera explícita, no eliminar historial útil silenciosamente.

Consultar [plantilla de decisiones](references/decision-log.md).

## Registro estructurado (v2.1)
Si está disponible el repositorio completo, `python -m tools.design_evaluation feedback decisiones.json` valida estructura, alcance y reemplazos explícitos; no crea memoria ni aplica reglas. Mantener decisiones reales fuera del repositorio público. Solo considerar reglas confirmadas y pertinentes al trabajo actual; resolver contradicciones, sin promocionar excepciones de pedido a requisitos globales.

## Memoria evolutiva v2.6
Con el toolkit local, `bytutti memory init` crea una base SQLite privada fuera del repositorio. Registrar aprendizajes con `propose` y confirmar únicamente con autorización real del usuario mediante `approve`; una sustitución explícita conserva el historial. `recall` devuelve reglas confirmadas pertinentes por marca/pedido/producto/técnica y detecta conflictos. El brief actual prevalece. `packet` integra el resultado con una etapa design-memory lista, sin modificar el contexto ni aprobar automáticamente. Consultar [contrato de memoria](references/memory-contract.md). Sin herramienta o autorización, trabajar manualmente y declarar la limitación.

## Handoff coordinado
Si el agente entrega un paquete de orquestación, conservar el contexto común (texto exacto, elementos bloqueados, alcance permitido, medidas y restricciones). Consumir los resultados upstream pertinentes y entregar únicamente el resultado propio solicitado con evidencia o limitaciones explícitas. Si detectás un conflicto anterior, pedir corrección acotada sin modificar lo bloqueado. También funciona de forma independiente; no afirmar que se ejecutó una herramienta o revisión que no se realizó.

## Aceptación
Cada aprendizaje tiene alcance y evidencia; decisiones aprobadas se preservan; solicitud actual prevalece; ningún dato privado se publica sin autorización específica.


## Aprendizaje continuo v2.10
Ante retroalimentación, separar ajuste puntual del pedido, indicio recurrente y preferencia duradera explícita. Si hay almacenamiento privado autorizado y toolkit actual, habilitar `memory learning-init` una vez; registrar observaciones mínimas con `feedback`, revisar candidatos con `learning-review`, y crear propuesta con `learning-stage` solo después de revisar evidencia y alcance. Dos pedidos distintos coincidentes del mismo producto/técnica o una preferencia permanente explícita permiten proponer; no confirman. `learning-provenance` muestra fuentes; una aprobación explícita del valor y alcance permite `approve`. Si hay contradicción o evidencia reciente, no reutilizar ni forzar la aprobación. El brief actual gana. No registrar datos de clientes ni afirmar acceso persistente si no existe.
