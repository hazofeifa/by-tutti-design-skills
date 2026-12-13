# Contributing / Cómo contribuir

## English

- Open an issue describing the problem, expected behavior and reproduction steps; use synthetic or authorized examples.
- Fork the repository and create a focused branch.
- Keep each skill independent, with an accurate trigger description, actionable workflow, constraints and acceptance criteria.
- Do not claim unsupported tools, technical checks or platform compatibility.
- Preserve existing content unless a change is justified. Update the changelog and include test evidence where relevant.
- Open a pull request explaining the rationale and privacy/licensing considerations.
- Never contribute client names, photos, proprietary designs, personal data, credentials or restricted assets.
- Contributions are made under the repository's MIT license.

## Español

- Abrí un issue con el problema, resultado esperado y pasos de reproducción; usá ejemplos ficticios o autorizados.
- Creá un fork y una rama para cambios específicos.
- Mantené las skills independientes, con activación clara, pasos, restricciones y criterios verificables.
- No afirmés herramientas, verificaciones técnicas ni compatibilidad que no estén demostradas.
- Actualizá el registro de cambios y adjuntá evidencias de prueba cuando corresponda.
- Abrí un pull request explicando el cambio y sus consideraciones de privacidad y licencia.
- No compartás datos de clientes, fotografías, diseños privados, credenciales ni recursos sin derecho de distribución.
- Las contribuciones se realizan bajo la licencia MIT del repositorio.


## Distribution and releases

Run `python -m unittest discover -s tests -v` and `python -m tools.distribution doctor` before a PR. Update `tools/_version.py` and CHANGELOG.md together for a versioned release; build locally with `python scripts/build_release.py dist/release` (new directory). Only maintainers should create matching release tags. Keep generated wheels, build directories, customer files and secrets out of commits. The CI matrix tests the installed package as well as source.
