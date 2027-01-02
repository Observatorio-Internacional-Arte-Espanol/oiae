# Observatorio Internacional del Arte Español
## Protocolo de inteligencia internacional 1.0
**Fecha de edición: 2 de enero de 2027 · Índice OIAE 2.0**

### 1. Objeto y unidad de observación
El OIAE analiza la presencia internacional documentada de obras de artistas españoles fuera de España. La unidad de observación es la obra individualmente identificada en una localización: título o designación, autoría, sede o entidad, ciudad, país y fuente. El censo es el universo investigado, no una estimación exhaustiva de todas las obras españolas en el mundo.

Las modalidades computables son colecciones permanentes, exposiciones temporales vigentes y arte público. Ferias, bienales y subastas se estudian en otras áreas del OIAE y no puntúan por el mero anuncio de un evento. Una obra de autoría compartida ocupa un solo registro y puede reconocerse en varias fichas de autor.

### 2. Acreditación y estado de las fuentes
Se aplican los criterios del Atlas y del Índice: fuente identificable; autoría y obra identificadas; localización fuera de España; acreditación documental vigente (fecha consultada no anterior en más de siete días al corte); apertura y clausura documentadas cuando existen. Un resultado negativo decisivo o bloqueo por retirada excluye la obra. Una consulta no concluyente no renueva el sello y no demuestra ausencia física. El arte público se mide por su localización documentada; una comprobación documental no equivale a visita presencial. No se asigna un cero interpretativo a un artista sin obras acreditadas.

### 3. Índice de internacionalización y rankings
Sea P el número de países, S el número de sedes o entidades distintas por ciudad y país, O el número de obras acreditadas. Cada artista se evalúa con:

**I = 40 P/(P+5) + 35 S/(S+8) + 25 O/(O+20).**

La puntuación se trunca a dos decimales. El rango teórico se aproxima a 100 y no tiene topes rígidos. Las tres modalidades reciben igual tratamiento por obra. Los empates se ordenan por países, sedes y obras; si todo coincide se comparte puesto. La puntuación y los puestos se calculan con el mismo motor que las fichas del directorio. La agrupación por época es editorial y se aplica a la trayectoria del artista, no al año de cada obra. El índice mide presencia, no calidad, notoriedad, reputación institucional o precio.

### 4. Panorama y análisis territorial
Se cuentan claves de obra distintas. Las sedes se identifican mediante el nombre normalizado de la entidad, ciudad y país, siguiendo el mismo criterio del índice. Las cuotas geográficas se calculan sobre el total de obras acreditadas del corte, no sobre un total mundial. Las agrupaciones por época contabilizan claves distintas en cada periodo; una coautoría entre periodos puede aparecer en más de uno. Las diferencias de cobertura entre países, técnicas, instituciones y fuentes afectan a la interpretación.

### 5. Comparador
Todas las cifras del comparador se calculan sobre un mismo corte vigente. Se muestran hasta tres autores, su puntuación, posición global, modalidades y distribución por país. Una coincidencia geográfica significa evidencia para todos los autores seleccionados en el mismo país, no que hayan compartido una exposición.

### 6. Serie histórica
Tras una revisión completa del monitor se genera un corte automático usando el motor de cálculo de la web. La fecha es la fecha de intento de consulta del monitor en hora de Madrid. Se verifica la correspondencia con el manifiesto, la presencia de todos los resultados previstos y una única fecha de intento. Un corte puede incluir evidencias anteriores aún vigentes y resultados no concluyentes; no constituye una verificación física simultánea de todas las obras. La generación real se registra con fecha y hora UTC.

Cada día conserva una sola observación: la ejecución completa más reciente de esa fecha. Si no se ejecuta o el archivo falla, no se genera un valor ficticio. El archivo editorial del 1 de enero de 2027 (500 artistas, 1.725 obras, 54 países; reclasificación de modalidades del 2 de enero) está separado y no constituye una observación automática.

### 7. Comparabilidad y radar
Cada universo de trabajo incluye las claves, fuentes, localizaciones, modalidades, atribuciones y clasificación de autores documentadas. Se conserva con huella SHA-256. El índice diario declara la versión de metodología y la huella de su universo. Se calculan cambios de índice únicamente si las dos fechas tienen el mismo universo y método. Los artistas incorporados a la evidencia vigente o sin evidencia al final se presentan por separado; no se imputan puntuaciones iniciales o finales iguales a cero. La suma de altas y bajas de obra refleja cambios en la elegibilidad del inventario, no necesariamente inauguraciones o retiradas. Las diferencias de respuesta y cambios documentales pueden explicar movimientos. El radar no clasifica potencial económico ni emplea la edad como definición de un artista emergente.

### 8. Cuaderno mensual
Se utiliza la primera y última observación automática archivada de cada mes y se indica el intervalo real. Si solo existe una fecha, no se calcula evolución. Si cambia el universo o el método, no se atribuyen diferencias de índice a evolución artística. El cuaderno es una lectura descriptiva automatizada, no una publicación revisada por pares ni un informe editorial firmado.

### 9. Reproducibilidad y acceso abierto
- `history.json`: índice cronológico de cortes con totales, geografías, épocas, resultados de consulta, versión y huella de universo.
- `daily/AAAA-MM-DD.json`: corte de observación; métricas de autores, países, periodos y entidades; claves vigentes con sello de acreditación y estado; resultados excluidos con estado y bloqueo cuando proceda.
- `universes/<SHA-256>.json`: metadatos de las obras y registro de autores del universo, conservados una vez por revisión.
- `reference-2027-01-01.json`: referencia editorial histórica, separada.
- El campo `active` contiene [clave, fecha de última acreditación, estado, fuente alternativa opcional, localización observada opcional]. `excluded` contiene [clave, estado, última acreditación conocida, bloqueo, fuente opcional].
- Las huellas se calculan sobre el JSON con claves ordenadas, codificación UTF-8 y separadores compactos; no incluyen el salto de línea final. El hash del feed permite contrastar la revisión con el archivo de estado conservado en el repositorio.
- Las exportaciones CSV del comparador, el perfil territorial y la serie incluyen fecha o método según corresponda. Se conservan las fuentes por obra.

**Cita sugerida:** Observatorio Internacional del Arte Español (2027), *Protocolo de inteligencia internacional*, versión 1.0, índice OIAE 2.0. Añadir fecha de consulta y fecha de observación cuando se citen cifras.

### 10. Limitaciones
La cobertura es parcial y dinámica; no equivale a muestra probabilística. Existe heterogeneidad de disponibilidad, velocidad de actualización, fuentes y documentación de exposiciones o arte público. Un título reconocido no garantiza accesibilidad pública permanente. No se extrapolan cifras a un universo desconocido. La publicación y el análisis deben mantener explícitos el alcance, la fecha de consulta, la metodología y la incertidumbre.
