# OIAE — Observatorio Internacional del Arte Español

Web estática de acceso abierto, sin dependencias externas, cookies analíticas ni costes de alojamiento propios. Abrir `index.html` para verla localmente. El informe 2026 y las futuras publicaciones están identificados como pendientes; no hay informes ficticios ni formularios sin servicio.

## Publicación gratuita

1. Crear una cuenta de GitHub (o acceder a una existente). Para una web personal con la dirección `https://USUARIO.github.io/`, crear un repositorio público llamado exactamente `USUARIO.github.io`. También se puede publicar como proyecto bajo `https://USUARIO.github.io/REPOSITORIO/`.
2. Una vez conocida la dirección real, ejecutar desde esta carpeta `python configurar_url.py https://USUARIO.github.io/` (o la dirección del proyecto). Se añade la URL oficial, los datos estructurados, el sitemap y la referencia de robots.txt. Si no se dispone de Python, la web funciona igualmente y estos elementos pueden añadirse después.
3. Subir los archivos a la raíz del repositorio, incluyendo `.nojekyll`, `index.html`, `robots.txt`, `404.html` y `sitemap.xml` si se ha generado. Configurar Settings > Pages, seleccionar Deploy from a branch, rama main y carpeta /(root).
4. Esperar a que GitHub Pages indique la dirección publicada y comprobarla.

## Visibilidad en Google

- En Google Search Console, añadir una propiedad de prefijo de URL que coincida con la dirección publicada.
- Verificar la propiedad mediante el archivo HTML facilitado por Google (subirlo a la raíz del sitio).
- Si se generó, enviar `sitemap.xml` y solicitar indexación de la portada con la herramienta Inspección de URLs.
- Vincular la URL real desde la página de LinkedIn del Observatorio y futuras publicaciones.
- Google decide si indexa y cómo ordena sus resultados; ninguna herramienta garantiza una fecha ni una posición.

## Edición

Todo el diseño, contenido y las interacciones se encuentran en `index.html`. La metodología todavía es el planteamiento inicial, pendiente de desarrollar. Las fuentes enlazadas en Seguimiento internacional permiten verificar los casos iniciales; no equivalen a publicaciones analíticas ya finalizadas.

Cuando un informe esté concluido, sustituir el estado «En preparación» y enlazar su PDF o página. Añadir la URL de LinkedIn cuando se haya confirmado y mantener la información institucional y las fuentes actualizadas.
