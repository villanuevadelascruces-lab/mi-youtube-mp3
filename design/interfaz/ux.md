# Diseño UX/UI — YT2MP3

- **Requisito:** FR-02, GUI de escritorio opcional; terminal permanece disponible.
- **Persona y objetivo:** usuario de Windows que pega uno o varios enlaces, elige destino y controla el proceso con pocos pasos.
- **Propuesta de pantallas:** una ventana principal con área de enlaces, destino y botón para elegir carpeta; controles de formato/calidad; botón principal «Iniciar descarga»; lista/tabla de trabajos con estado y progreso; zona de actividad y resumen. Botón «Abrir terminal» inicia la versión de consola en una ventana separada.
- **Flujos:** estado vacío → pegar enlaces → elegir carpeta → iniciar → progreso → completado/parcial/error. Acciones secundarias: quitar enlace antes de iniciar, cancelar trabajo activo, abrir carpeta de salida y volver a añadir enlaces. La opción de listas empieza desmarcada. El ajuste para vigilar URL copiadas y traer la ventana al frente está activado en la configuración inicial; puede desactivarse desde la interfaz y solo funciona mientras la app está abierta. Confirmar antes de cancelar una descarga activa.
- **Estados:** entrada vacía, enlace repetido o inválido, destino sin permiso, FFmpeg ausente, yt-dlp fallido, una entrada de lista falla, procesamiento, cancelación y finalización mixta.
- **Escritorio:** ventana adaptable, jerarquía clara, controles nativos, barra de estado con disponibilidad de FFmpeg. Sin paneles decorativos que desplacen el trabajo principal.
- **Accesibilidad:** orden lógico con Tab, etiquetas asociadas, foco visible, botones con texto, errores no indicados solo por color y progreso anunciado en texto.
- **Visual:** paleta azul petróleo saturado y cobre en ambos temas. Día: fondo exterior gris piedra, superficie principal arena, cabecera salvia más intensa, paneles oliva grisáceo y campos marfil (sin blanco puro); petróleo profundo para acciones y cobre vivo para progreso. Noche: fondo casi negro verdoso, paneles grafito, texto marfil y naranja cobrizo de alto contraste para acciones y progreso. Verde reservado para éxito. Selector de tema y botón «Abrir terminal» en cabecera.
- **Mockup:** `mockup.html` (estático, datos ficticios; no inicia descargas).
- **Decisión:** diseño de ventana y paleta azul petróleo/cobre aprobados por el usuario. Aplicación real y mockup actualizados.

## Guion de revisión

1. Añadir dos enlaces y cambiar el destino.
2. Detectar vacío y errores de configuración sin comenzar trabajo.
3. Iniciar y observar que la ventana responde mientras trabaja.
4. Comprobar progreso, fallo parcial, cancelación y carpeta de salida.
5. Repetir con teclado y en ancho de ventana reducido.
