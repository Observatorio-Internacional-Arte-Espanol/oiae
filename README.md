# OIAE · Monitor de presencia internacional
Versión de referencia: 1 de enero de 2027.

## Alcance
El inventario archivado conserva 500 artistas con obras acreditadas, 1.725 obras y 54 países/territorios. Se han configurado comprobaciones de 1.092 fichas (63,3 %) en 64 instituciones: 748 de colecciones permanentes y 344 de exposiciones temporales. 118 usan las API del Met y Cleveland; 680 emplean reglas específicas de páginas de objetos y 294 verifican fechas, programa y obra de una exposición. El número de fichas configuradas **no** es el de fichas confirmadas. Tras la primera ejecución se publicarán los resultados observados; antes de ella el estado automático es pendiente.

## Instalación gratuita en GitHub Pages
1. Descarga y descomprime el ZIP.
2. En tu repositorio público, sube/reemplaza `index.html`. Añade las carpetas `data`, `scripts` y `.github/workflows` conservando las rutas. No subas el ZIP sin descomprimir.
   - Si la interfaz de GitHub no admite la carpeta oculta, usa Add file > Create new file y escribe como nombre `.github/workflows/oiae-monitor.yml`. Copia el contenido del archivo correspondiente. Puedes usar GitHub Desktop para cargar las carpetas de una sola vez.
   - Conserva los archivos propios del repositorio (p. ej. CNAME). Este flujo publica el HTML autocontenido, el JSON de resultados y el CNAME si existe.
3. En Settings > Pages, en Build and deployment > Source, selecciona **GitHub Actions**. (El nuevo flujo publica directamente, no depende del método de publicación anterior).
4. En Actions, abre «OIAE · Comprobación diaria y publicación». Si procede, autoriza la ejecución de GitHub Actions, y pulsa Run workflow en la rama predeterminada. Si la ejecución se inicia antes de cambiar Pages a GitHub Actions, vuelve a ejecutarla después.
5. Comprueba los logs. La primera verificación puede tardar varios minutos o más, sobre todo con catálogos dinámicos. Al terminar el flujo, la web publicará los resultados y el atlas mostrará la hora de revisión. Las comprobaciones posteriores están programadas a las 04:23 UTC (05:23 CET, 06:23 CEST); GitHub puede retrasar o suspender ejecuciones. Los repositorios públicos usan runners estándar gratuitos. GitHub puede desactivar los flujos programados tras 60 días sin actividad.
6. Si el primer paso de guardado falla por permisos de repositorio, revisa Settings > Actions > General: el workflow necesita poder escribir el JSON. No utilices claves ni servicios de pago. Si existe protección de rama que impide escribir, adapta la política a tu configuración o conserva la ejecución para revisión manual antes de cambiarla.

## Método
- Met y Cleveland: ID, título y ubicación vigente del catálogo. La ausencia de una ubicación no se presenta como certeza de retirada.
- Picasso Paris, Dalí Museum, NGA, Barnes, Louvre, MoMA, National Gallery, Mia, LACMA, Pinakothek, MFAB y Walters: identidad individual y señal específica de exposición. Dalí puede requerir JavaScript y se consulta con Chromium sin autenticación si el HTML no aporta información.
- Exposiciones: fechas de inicio y cierre publicadas, evento y obra/autor identificables en el mismo sitio institucional o checklist enlazado. Si un catálogo externo únicamente contiene la obra histórica, no acredita que esté en ese evento. No se inventan prórrogas. Fechas ambiguas y títulos genéricos quedan pendientes.
- El monitor evita tratar respuestas HTTP 200, presencia en colección, fichas históricas, o robots/bloqueos como prueba positiva. Respeta las restricciones robots.txt que puede comprobar, limita solicitudes por dominio y consolida URLs repetidas.
- Estado confirmado: actualiza la fecha de acreditación y, en API, la sala. Si el HTML acredita exposición sin ubicación revalidada, la ficha remite a la fuente para consultar la sala.
- Retirada/fin documentado: deja de contar. Un error posterior no hace reaparecer una retirada; se requiere confirmación positiva.
- Error o revisión: conserva la última fecha acreditada, **sin** renovarla. Si pasa la ventana metodológica de siete días, deja de contar. El resto del censo requiere revisión editorial; no se presume actualizado.
- El botón de actualización lee el JSON publicado; si aún no existe ninguna ejecución válida, mantiene las consultas de API previas como alternativa. El navegador consulta el archivo de estado cada diez minutos mientras la página está abierta; el monitor de las instituciones se ejecuta una vez al día, no por cada visita.
- El índice y el ranking utilizan las mismas fichas vigentes que el atlas. La edición histórica no se altera. El calendario de eventos no se reescribe con resultados de obras: se conserva su agenda, y el filtro de cierre excluye obras temporales finalizadas del índice.
- La automatización inicial se refiere a las fichas del censo de partida. Para incluir obras nuevas en el monitor, incorporar sus identificadores y reglas a OIAE y al manifiesto, actualizar los metadatos de cobertura y revalidar el sistema. Las consultas automáticas no certifican presencia física ni cambios aún no publicados por el museo.

## Pruebas y ejecución local
`python -m unittest discover -s scripts -p 'test_*.py'` ejecuta pruebas sintéticas de API, HTML, cancelación por vencimiento, identidad y manejo de errores. `python scripts/oiae_monitor.py --rule picasso --limit 3` realiza una comprobación real parcial si hay acceso a Internet. Para verificar el catálogo dinámico del Dalí, instala Playwright y Chromium y añade `--browser`. Se requiere pdftotext para documentos PDF. El JSON inicial contiene una lista vacía de resultados, no datos simulados.

La automatización se preparó y se comprobó localmente con datos de prueba; la comprobación masiva real debe ejecutarse en el repositorio. Los sitios pueden cambiar sus formatos o restringir accesos. Una carrera de edición del repositorio o un fallo de GitHub Pages puede requerir reejecución.

Referencias técnicas:
- https://docs.github.com/es/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages
- https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows
- https://openaccess-api.clevelandart.org/api/docs
- https://metmuseum.github.io/
