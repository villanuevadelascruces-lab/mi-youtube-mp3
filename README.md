# YT2MP3

Aplicación para convertir vídeos individuales o listas de YouTube a archivos MP3 con [yt-dlp](https://github.com/yt-dlp/yt-dlp) y FFmpeg. Incluye una interfaz gráfica de escritorio para Windows y una interfaz de terminal.

> Usa la aplicación únicamente con contenido que tengas derecho a descargar. Comprueba las condiciones aplicables al contenido, a YouTube y a las herramientas que instales.

## Funciones

- Interfaz gráfica con cola secuencial, destino configurable y calidad MP3 de 128, 192, 256 o 320 kbps.
- Por defecto descarga el vídeo/canción individual. La opción de listas completas comienza desmarcada.
- Progreso porcentual y estado de cada elemento, errores resumidos y cancelación de la descarga activa y las siguientes.
- Botón para abrir el destino y botón para abrir la terminal en una ventana separada.
- Temas de día y noche en azul petróleo y cobre; guarda las preferencias localmente.
- Pegado con el botón **Pegar ahora** y vigilancia opcional del portapapeles en Windows. Al activarla, la aplicación añade URL nuevas de YouTube copiadas y se trae al frente. La vigilancia está activada por defecto en la configuración actual y puede desactivarse desde la interfaz.
- Interfaz de terminal conservada, con varias URL, listas y hasta cuatro procesos en paralelo.
- Instalador de Windows que prepara el entorno, yt-dlp y FFmpeg, y crea accesos separados a la terminal y a la GUI.

## Instalación en Windows

1. Descarga el repositorio desde **Code → Download ZIP** y extrae la carpeta, o clónalo con Git.
2. Ejecuta `instalar.bat` desde la carpeta del proyecto.
3. El instalador comprueba Python y Tkinter, crea `.venv`, instala/actualiza yt-dlp, comprueba o instala FFmpeg y crea los accesos **YT2MP3** y **YT2MP3 Interfaz** en el Escritorio.
4. Al final puedes abrir la interfaz gráfica. También puedes iniciar cada modo desde los accesos o con los BAT de esta carpeta.

El instalador usa Python de usuario y no requiere elevación como administrador. Si falta Python, intenta instalarlo con `winget` y después desde python.org. Descarga FFmpeg desde las fuentes definidas en `instalar.bat` cuando no encuentra uno utilizable en el equipo.

Para actualizar yt-dlp y reparar los accesos, vuelve a ejecutar `instalar.bat`. Si cambias de ubicación el proyecto, ejecútalo de nuevo para que los accesos apunten a la nueva ruta.

## Uso de la interfaz gráfica

Abre **YT2MP3 Interfaz** o ejecuta `yt2mp3-gui.bat`.

1. Pega una o más URL, una por línea, o copia una URL para que la vigilancia del portapapeles la añada.
2. Elige la carpeta de salida y la calidad MP3.
3. Deja **Incluir listas completas** desmarcado para procesar elementos individuales. Actívalo para que las URL de listas descarguen todos sus elementos.
4. Pulsa **Iniciar descarga**. La tabla muestra estado y porcentaje por elemento.
5. Puedes cancelar la cola o abrir la carpeta de destino. Una carpeta inexistente se crea al iniciar la descarga tras confirmarlo.

**Pegar ahora** procesa el texto que ya esté en el portapapeles. La vigilancia automática se puede activar o desactivar en la misma ventana. Esta función observa el portapapeles mientras la aplicación está abierta; solo extrae URL de `youtube.com` y `youtu.be` y no envía el contenido del portapapeles a ningún servicio.

Las preferencias de tema, carpeta, calidad, listas y vigilancia se guardan en `%USERPROFILE%\.yt2mp3\settings.json`.

## Uso de la terminal

Ejecuta `yt2mp3.bat` y sigue las indicaciones:

- Introduce una carpeta de salida o pulsa Enter para usar `Música descargada` dentro del proyecto.
- Escribe una URL por línea. Una línea vacía empieza la cola.
- Un enlace que incluya una canción y una lista pregunta si quieres descargar **solo esta canción como un archivo MP3** o **la lista completa como archivos MP3**.
- Al finalizar muestra el resultado por URL y permite continuar, cambiar la carpeta o salir.

También puedes iniciar la terminal desde el botón **Abrir terminal** de la GUI.

## Requisitos y compatibilidad

- Windows 10/11 para el instalador y los accesos directos incluidos.
- Python 3.10 o posterior para ejecución manual; el instalador detecta/instala Python 3.14.
- Tkinter para la interfaz gráfica (incluido en la distribución de Python usada por el instalador).
- yt-dlp, instalado en el entorno virtual por `requirements.txt`.
- FFmpeg para convertir el audio a MP3. El programa busca primero `ffmpeg\bin` y `ffmpeg` dentro del proyecto y después el `PATH`.

La aplicación de terminal y el backend usan Python, por lo que pueden ejecutarse manualmente en otros sistemas con Python, Tkinter y FFmpeg disponibles. El instalador, los BAT, los accesos de escritorio y la integración del portapapeles están pensados para Windows.

## Desarrollo

Desde la raíz del proyecto, en PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe yt2mp3.py
.\.venv\Scripts\python.exe yt2mp3_gui.py
```

El backend forma argumentos para yt-dlp y supervisa el proceso para recoger progreso y permitir cancelación. La GUI usa Tkinter y ejecuta la cola en un hilo de trabajo para mantener la ventana receptiva. No se necesitan dependencias de interfaz adicionales.

## Pruebas

Ejecuta la suite con el Python del entorno virtual:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

La suite cubre comandos y errores del backend, eventos de progreso en la GUI, apertura del destino y extracción de URL copiadas. Una prueba de integración genera un vídeo y audio sintéticos con FFmpeg, los sirve exclusivamente por HTTP en `localhost`, los convierte con yt-dlp y comprueba el MP3 y el progreso al 100 %. No accede a YouTube ni descarga contenido externo.

## Archivos principales

| Archivo | Función |
|---|---|
| `yt2mp3.py` | Backend compartido y aplicación de terminal |
| `yt2mp3_gui.py` | Interfaz gráfica, preferencias, cola y progreso |
| `yt2mp3.bat` | Lanzador de terminal y entrada secundaria de GUI |
| `yt2mp3-gui.bat` | Lanzador directo de la GUI |
| `instalar.bat` | Preparación de dependencias y accesos de Windows |
| `requirements.txt` | Dependencias Python |
| `tests/` | Pruebas unitarias y de integración local |
| `design/interfaz/` | Ficha UX y mockup de referencia |
| `docs/status.md` | Estado y limitaciones conocidas |

## Limitaciones conocidas

- No se ha certificado compatibilidad con todas las versiones de Windows, redes o formatos que pueda entregar YouTube. yt-dlp y YouTube pueden cambiar; vuelve a ejecutar el instalador para actualizar yt-dlp.
- La prueba automatizada valida el flujo completo con medio sintético local. No sustituye una prueba manual con una URL a la que tengas derecho de acceso.
- Al cancelar, el proceso activo puede dejar un archivo parcial que puedes borrar manualmente.
- El resumen cuenta URL/procesos solicitados; en una lista no representa necesariamente el total de canciones descargadas.
- El instalador descarga Python y FFmpeg desde fuentes externas cuando hacen falta. Revisa `instalar.bat` antes de modificar esas fuentes.

## Licencia

Este proyecto se distribuye bajo la licencia MIT; consulta [LICENSE](LICENSE). yt-dlp, FFmpeg y sus componentes se distribuyen bajo sus propias licencias.
