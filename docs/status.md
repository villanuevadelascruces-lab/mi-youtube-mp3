# Estado y relevo

- **Objetivo y perfil:** herramienta Windows con GUI opcional y terminal. Perfil LIGHT.
- **Arquitectura:** Python CLI, yt-dlp como proceso hijo y FFmpeg para extracción; ver README y `yt2mp3.py`.
- **Fase y alcance:** CLI, GUI e instalador implementados y verificados localmente. README completo; cambios preparados para publicar en el repositorio configurado.
- **Funcionalidad:** CLI endurecida. GUI `yt2mp3_gui.py`: cola, calidad, listas desmarcadas, cancelación, progreso porcentual por salida `--newline` de yt-dlp, estado por elemento, botón Abrir carpeta, preferencias y temas petróleo/cobre. Portapapeles y Abrir terminal conservados. Instalador crea accesos para terminal/GUI y ofrece iniciar GUI.
- **Pruebas:** Python 3.14.10 / Tk 9.0; yt-dlp 2026.12.12; FFmpeg local devuelve versión. Instalador ejecutado: confirmó dependencias y creó `YT2MP3.lnk` y `YT2MP3 Interfaz.lnk`, con destinos verificados. `.venv\\Scripts\\python.exe -m unittest discover -s tests -v`: 10 pruebas aprobadas; una integración recorre HTTP local → yt-dlp → FFmpeg → MP3 y confirma progreso al 100 %. Otra prueba comprueba propagación de progreso/resumen en GUI simulado; también se cubre apertura de carpeta simulada. `py_compile` y `git diff --check`: aprobados.
- **Límites:** prueba real contra YouTube no ejecutada; el flujo de extracción se verificó con medio sintético servido en localhost, sin contenido ajeno. No se verificó en otro Windows. El instalador descarga ejecutables externos sin fijar versiones ni validar hashes. El resumen de lista cuenta solicitudes/procesos, no cada canción de una lista.
- **Diseño GUI:** `design/interfaz/ux.md` y `design/interfaz/mockup.html`. Temas día y noche azul petróleo/cobre.
- **Límites:** la GUI se instanció en una prueba de integración con backend simulado; no se comprobó visualmente cada estado ni se hizo descarga real. Cancelar detiene el proceso activo, pero puede dejar un archivo parcial de yt-dlp.
- **Siguiente paso:** publicar cambios revisados en `origin/main`, autorizado por el usuario. No se realizó prueba con una URL de YouTube; la integración validada usa medios sintéticos locales.
