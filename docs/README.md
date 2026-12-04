# Documentación del proyecto Biblioteca UNAMBA

Esta documentación se contrastó con el código y el SQL actuales el 4 de diciembre de 2026. Describe el estado observado, no la arquitectura que se quisiera implementar.

- [Mapa de archivos](MAPA_DE_ARCHIVOS.md): estructura y ubicaciones vigentes.
- [Arquitectura actual](ARQUITECTURA_ACTUAL.md): Django MVT, rutas, datos y reconocimiento facial.
- [Informe de auditoría y mejoras](INFORME_AUDITORIA_Y_MEJORAS.md): aciertos, discrepancias, riesgos y plan recomendado.
- [Referencia visual](referencias/README.md): propósito del HTML de referencia que se conserva.
- [Documento de estructura anterior](README_estructura_anterior.md): archivado; no usar como guía de ejecución.

## Alcance de esta revisión

Se inspeccionaron `backend/config`, modelos, vistas, URLs, formularios, servicios, pruebas, reconocimiento facial, templates, estáticos, SQL, settings, dependencias y documentación. Solo se modificaron documentos dentro de `docs/`. No se cambió Python, HTML, CSS, JavaScript, settings, SQL, variables de entorno, datos ni archivos de entorno.

No se creó documentación OpenAPI/C4 ni de Docker como si esas piezas existieran. El informe registra que REST desacoplado, microservicio facial y Compose no están presentes en el árbol actual.
