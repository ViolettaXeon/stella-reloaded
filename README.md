# Stella Reloaded — fuente Android / ARM64

Identificador Android: `app.stella.reloaded`. Proyecto Gradle para Android Studio (JDK 17, SDK 35, Gradle 8.9, AGP 8.7.3).

## Construcción y firma

1. Instala Rust y el target `aarch64-linux-android`, además del Android NDK. Consulta el proyecto Rust en `engine/` y el ejemplo de variables de compilación en `tools/build_native_rust.py`; sus rutas corresponden al entorno de desarrollo anterior y deben adaptarse a tu PC.
2. Compila `stella-app` como biblioteca para ARM64. Copia el resultado Android como `app/src/main/jniLibs/arm64-v8a/libstella_revamped.so`. El nombre interno de la biblioteca se conserva y no es el identificador del paquete.
3. Genera privadamente los recursos de ejecución con tus archivos del juego. El instalador espera `app/src/main/assets/runtime/data.pack` y `files.json`. `tools/recover_resources.py` y `tools/stage_native_android.py` documentan la extracción y el formato; necesitan adaptación de rutas y los archivos privados del proyecto anterior.
4. Abre esta carpeta en Android Studio. Usa Gradle 8.9 y sincroniza. Después selecciona **Build → Generate Signed App Bundle / APK** y tu propia clave. El repositorio no incluye claves ni una configuración de firma personal.

El build se detiene explícitamente si falta la biblioteca o el runtime privado. Este repositorio de código no es un juego autónomo y no se ha verificado aquí una compilación Android completa.

## Estado recuperado

`engine/` y las actividades Android se recuperaron del paquete fuente 0.6 guardado en Drive. `development/caves/` conserva los scripts del avance 04: es desarrollo experimental, no se activa en el APK. La simulación de Caves todavía presenta colapsos antes del lanzamiento. Las correcciones posteriores a ese archivo que no fueron respaldadas no están disponibles en el entorno actual.

Se excluyen APK, bibliotecas compiladas, claves, imágenes y recursos extraídos. Los reemplazos Lua anteriores contienen código y bytecode del juego y tampoco se publican. Por ello los cambios de presentación que dependen de esos archivos se preparan de forma privada. El icono incluido es un vector genérico.

Se conserva la licencia del motor en `engine/LICENSE`; no concede derechos sobre los recursos del juego original.
