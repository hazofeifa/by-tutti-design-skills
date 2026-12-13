# Contrato de memoria privada

- Identificar una clave estable, ámbito (global, marca, pedido), identificador no sensible y condiciones opcionales de producto/técnica.
- Registrar una propuesta con decisión y evidencia realmente observada. Confirmar solo una autorización explícita; conservar fecha y fuente. Un ajuste para un pedido no crea una preferencia general.
- Recuperar exclusivamente coincidencias confirmadas. La solicitud actual gana a cualquier regla; pedido supera marca y global; en un mismo ámbito las condiciones más específicas tienen prioridad. Si dos valores de igual prioridad se contradicen, señalar el conflicto y no elegir en silencio.
- Sustituir de forma explícita una regla anterior del mismo ámbito y condiciones; la anterior queda retirada con historial.
- Usar el comando local opcional memory con base SQLite privada fuera del repo. No afirmar que tiene acceso a conversaciones anteriores, que aprende automáticamente ni que sincroniza dispositivos.
- No compartir bases, nombres de clientes o fuentes confidenciales. Las sugerencias son apoyo, no autorizaciones ni sustitutos de revisión visual/producción.
