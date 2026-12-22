# Especificación inicial

## FR-01 — Descargar contenido autorizado

Como usuario, quiero convertir un vídeo o una lista accesible en archivos MP3 en una carpeta elegida, para escuchar contenido que tengo derecho a guardar.

- Dado un enlace válido y herramientas disponibles, cuando inicia la descarga, entonces se produce MP3 de calidad configurada y se informa el resultado.
- Dado un destino o título con caracteres no válidos para Windows, cuando se guarda, entonces el nombre es seguro y no escapa del destino.
- Dado un error de red, extracción o conversión, cuando termina el intento, entonces se informa el fallo sin detener otros elementos.
- Dado que se procesa una URL, cuando yt-dlp comunica avance, entonces la GUI muestra su porcentaje y estado.
- Dado que se inicia sin interacción, cuando stdin no está disponible, entonces la aplicación termina o aplica valores documentados en lugar de quedar bloqueada.

## FR-02 — Interfaz gráfica opcional

Como usuario, quiero poder abrir una interfaz de escritorio sencilla o seguir usando la terminal, para elegir el modo que me resulte más cómodo sin perder las funciones actuales.

- La interfaz gráfica permite pegar varias URL, seleccionar carpeta destino, elegir MP3 y calidad y empezar o cancelar una cola.
- Muestra porcentaje de progreso por elemento, estado, errores comprensibles y resumen; mantiene las acciones disponibles por teclado y etiquetas accesibles.
- La descarga corre fuera del hilo de UI, permite cancelar procesos y no bloquea la ventana.
- La terminal sigue siendo invocable por el launcher existente y conserva descarga individual y listas.
- La GUI nativa se inicia mediante `yt2mp3-gui.bat`; el flujo de terminal se conserva en `yt2mp3.bat`.
- Incluir listas completas está desmarcado por defecto. Una opción puede vigilar el portapapeles mientras la GUI esté abierta; al detectar URL de YouTube copiadas, las añade y trae la ventana al frente. La vigilancia está activada por defecto en la configuración inicial del proyecto y se puede desactivar.
- Permite abrir la carpeta de destino desde la ventana, si ya existe.

### Decisión de arquitectura

GUI de escritorio Python basada en Tkinter (incluida con Python), reutilizando el backend yt-dlp. La paleta día y noche usa azul petróleo y cobre. Sin dependencias UI externas. «Incluir listas completas» empieza desmarcado. La vigilancia de portapapeles se puede activar; con la preferencia actual queda activada por defecto.

## Verificación

Pruebas automatizadas con mocks y una integración que crea medio sintético local, lo sirve por HTTP en localhost y verifica conversión/progreso de GUI a MP3, sin contactar YouTube.
