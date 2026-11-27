# Metodología, pipeline y arquitectura

## 1. Definición del problema

El sistema recibirá una colección de fotografías de un mismo objeto o escena tomadas desde diferentes posiciones y devolverá una representación geométrica 3D (nube de puntos y, si la densidad y calidad lo permiten, malla). El problema se acota a reconstrucción basada en imágenes RGB estáticas; no se promete escala absoluta sin una referencia conocida. La fase actual documenta el diseño y la configuración. No entrena ni ejecuta un modelo.

### Preguntas técnicas

1. ¿Qué proporción de capturas logra registrarse y qué densidad/calidad geométrica alcanza la reconstrucción?
2. ¿Cómo cambian precisión, completitud y tiempo al variar solapamiento, resolución y número de vistas?
3. ¿Qué recursos de CPU, RAM, GPU y tiempo requiere una reconstrucción reproducible en el entorno académico?

## 2. Datos: adquisición, control y anotación

**Fuentes planeadas.** Para evaluación reproducible se propone usar escenas de ETH3D o Tanks and Temples, que incluyen capturas multivista y referencias de evaluación; DTU es alternativa para objetos/escenas de laboratorio. El equipo verificará licencias y condiciones de descarga y citará el dataset antes de incorporarlo. Para pruebas propias se capturarán 20–50 vistas por objeto con teléfono o cámara, manteniendo exposición/enfoque constantes, recorriendo el objeto en anillos y buscando solapamiento visual aproximado de 60–80%. Se incluirá una regla o patrón de escala en capturas controladas.

**Manifiesto.** Cada conjunto tendrá `scene_id`, archivo, orden/pose si se conoce, resolución, fecha, cámara y notas de iluminación. No se requieren cajas delimitadoras ni clases de objeto: la salida objetivo es geometría. Las anotaciones de evaluación serán poses y nube/malla de referencia si el dataset las provee, o mediciones de escala y puntos de control para captura propia. CVAT/Roboflow no son necesarios para SfM/MVS.

**Partición.** Separar por escena/objeto, nunca por imagen aleatoria de la misma escena, para evitar fuga entre entrenamiento/ajuste y evaluación. COLMAP es una línea base geométrica sin entrenamiento supervisado; cualquier variante aprendida futura deberá respetar esta partición.

**Aumentos y preprocesamiento.** Corregir orientación EXIF, validar formato, retirar duplicados, preservar relación de aspecto y limitar resolución máxima configurable. No aplicar recortes o deformaciones independientes a cada vista porque rompen la geometría entre cámaras. Para evaluación de robustez pueden probarse perturbaciones fotométricas controladas (brillo/contraste/ruido) con registro de la transformación; no mezclar copias aumentadas con la evaluación primaria.

## 3. Selección del algoritmo y justificación

**Línea base: COLMAP SfM + MVS PatchMatch.** SfM extrae y empareja características, estima geometría relativa, registra cámaras y triangula puntos dispersos. MVS usa las poses y las vistas calibradas para estimar profundidad, fusionarla en una nube densa y opcionalmente generar una malla. COLMAP expone estas etapas por CLI y ofrece contenedor oficial con CUDA, lo cual reduce la instalación manual de dependencias nativas.

Esta arquitectura es adecuada como referencia académica porque permite inspeccionar poses, nube dispersa, mapas de profundidad y nube fusionada por separado. Sus límites esperados son sensibilidad a textura/iluminación/oclusiones, fallas si hay poco solapamiento, costo de cómputo y posible falta de escala absoluta. La primera versión prioriza reproducibilidad y explicabilidad sobre inferencia en tiempo real. Una GPU dedicada se recomienda para MVS denso; el modo CPU puede servir en escenas pequeñas, con menor velocidad.

## 4. Ciclo metodológico y pipeline de imágenes

```mermaid
flowchart LR
    A[Captura o lote de fotos RGB] --> B[Validar archivos, EXIF y conjunto]
    B --> C[Normalizar orientación y resolución]
    C --> D[Características y descriptores]
    D --> E[Emparejar vistas y geometría epipolar]
    E --> F[ SfM: poses y nube dispersa ]
    F --> G{Control de calidad}
    G -->|registro insuficiente| H[Devolver diagnóstico y pedir más vistas]
    G -->|aceptable| I[Undistort y preparar workspace]
    I --> J[MVS PatchMatch: mapas de profundidad]
    J --> K[Fusión estéreo: nube densa PLY]
    K --> L[Opcional: mallado y simplificación]
    L --> M[Evaluación geométrica y costo]
    M --> N[Artefactos y resumen JSON]
```

### Detalle de transformaciones

1. **Entrada:** multipart con varias imágenes RGB/JPEG/PNG. Verificar cantidad mínima, tamaño, extensión, decodificación, orientación EXIF y duplicados.
2. **Normalización:** aplicar rotación EXIF; convertir a RGB de 8 bits cuando corresponda; conservar relación de aspecto y reducir por escala isotrópica `s = min(1, Lmax / max(W,H))`. Nuevas dimensiones: `W' = round(sW)`, `H' = round(sH)`. No cambiar geometría entre vistas sin actualizar calibración.
3. **Tensor/modelo:** COLMAP clásico recibe archivos de imagen y parámetros de cámara/CLI, no un tensor PyTorch. Internamente extrae descriptores y optimiza poses y puntos. Esto evita describir erróneamente el sistema como una CNN con tensor de entrada.
4. **SfM:** detectar características; buscar correspondencias; estimar geometría epipolar y poses; bundle adjustment; producir cámaras registradas y nube dispersa.
5. **MVS:** undistort; estimar mapas de profundidad y normales con PatchMatch; filtrar/fusionar puntos consistentes entre vistas.
6. **Postproceso:** aplicar filtros de confianza/outliers configurados, exportar nube `PLY`; mallado es etapa opcional. No se usa NMS ni bounding boxes porque no es detección de objetos.
7. **Salida:** guardar identificador de trabajo, número de vistas recibidas/registradas, estado, tiempos, recursos disponibles y enlaces a artefactos.

### Criterios de captura sugeridos

- 20–50 imágenes por objeto en el piloto, ajustable al tamaño y complejidad.
- 60–80% de solapamiento aproximado entre vistas consecutivas.
- Evitar movimiento de objeto/cámara durante una secuencia, desenfoque y cambios bruscos de exposición.
- Para objetos brillantes/translúcidos, anotar el caso como difícil y considerar luz difusa/fondo mate.

## 5. Métricas de éxito

La revisión de calidad separará geometría, cobertura y costo. Se reportará promedio y dispersión por escena, nunca solo un ejemplo visual.

| Métrica | Definición/uso | Meta piloto propuesta |
|---|---|---|
| Tasa de registro | imágenes registradas / imágenes válidas | ≥ 80% |
| Precisión geométrica | distancia de predicción a referencia, tolerancia fija | mediana ≤ 1% de la diagonal de la escena |
| Completitud | proporción de referencia cubierta dentro de la tolerancia | ≥ 70% |
| F-score | media armónica de precisión y completitud a tolerancia definida | ≥ 0.70 |
| Chamfer Distance | distancia bidireccional entre nubes alineadas | reportar normalizada por diagonal |
| Tiempo total | segundos desde carga hasta nube/malla | registrar por escena y número de vistas |
| Latencia de API | recepción + validación + cola/ejecución | reportar p50/p95; sin meta de tiempo real en esta fase |
| Recursos | pico RAM, VRAM y CPU/GPU | registrar junto a cada ejecución |

Las metas son criterios iniciales para el piloto, no resultados observados ni una garantía. Para métricas geométricas se requiere referencia y alineación rígida; si no hay verdad terreno, se reportarán métricas internas y evaluación visual, identificadas como tal.

## 6. Arquitectura de red y despliegue local

```mermaid
flowchart LR
    U[Cliente: navegador o Postman] -->|POST multipart/form-data: fotos| A
    A[FastAPI en contenedor Docker] --> V[Validación de entradas y job_id]
    V --> Q[Cola de trabajos / almacenamiento local]
    Q --> P[Pipeline COLMAP CLI]
    P --> S[SfM: poses + nube dispersa]
    S --> D[MVS PatchMatch + fusión]
    D --> O[PLY y resumen de reconstrucción]
    O -->|GET estado / modelo| U
    A -->|JSON 202, job_id| U
```

El contenedor publica el puerto 8000 solo en la red privada del equipo (`0.0.0.0:8000`). El volumen `./data:/app/data` conserva cargas y resultados entre reinicios. El servidor y cliente deben estar en la misma LAN; usar IP local, firewall de perfil privado y no reenviar el puerto al router. La autenticación no está implementada en el esqueleto.

## 7. Contrato API

### `POST /v1/reconstructions`

- **Método:** POST
- **Contenido:** `multipart/form-data`
- **Campos:** `images` (2..100 archivos JPEG/PNG, cada uno ≤ 20 MB), `scene_name` opcional; `max_image_size` opcional (rango 800..3000 px).
- **Éxito:** `202 Accepted` con trabajo encolado; la ejecución no es síncrona para evitar mantener la conexión mientras procesa MVS.
- **Errores:** `400` conjunto inválido o <2 imágenes; `413` límites excedidos; `415` formato no soportado; `422` parámetros inválidos; `503` motor/cola no disponible.

Ejemplo de respuesta 202:

```json
{
  "job_id": "9e32c552-4a6a-4fa2-b671-a4aef23af14c",
  "status": "queued",
  "images_received": 28,
  "status_url": "/v1/reconstructions/9e32c552-4a6a-4fa2-b671-a4aef23af14c"
}
```

### `GET /v1/reconstructions/{job_id}`

```json
{
  "job_id": "9e32c552-4a6a-4fa2-b671-a4aef23af14c",
  "status": "succeeded",
  "images_received": 28,
  "images_registered": 25,
  "registered_ratio": 0.893,
  "point_count": 182430,
  "elapsed_seconds": 143.8,
  "artifacts": {"point_cloud": "/v1/reconstructions/9e32c552-4a6a-4fa2-b671-a4aef23af14c/model"},
  "error": null
}
```

Estados válidos: `queued`, `running`, `succeeded`, `failed`. `GET /v1/reconstructions/{job_id}/model` descarga `model.ply` cuando el estado es `succeeded`; si sigue procesando responde `409`, si no existe el identificador `404`.

### `GET /health`

```json
{"status":"ok","service":"multiview-reconstruction-api","engine_available":false}
```

`engine_available=false` es el valor del esqueleto hasta conectar y verificar COLMAP.

## 8. Riesgos y decisiones pendientes

- Confirmar SO, RAM, GPU/VRAM y compatibilidad del driver antes de fijar modo de ejecución real.
- Validar que la etiqueta de imagen Docker elegida permanezca disponible y compatible con el hardware institucional.
- Definir política de borrado/retención de imágenes y resultados; las cargas pueden contener información privada.
- El adaptador a COLMAP, cola persistente, control de concurrencia, autenticación y evaluación no están implementados en esta fase.

## Referencias técnicas consultadas

1. Schönberger, J. L. y Frahm, J.-M. *Structure-from-Motion Revisited*. CVPR, 2016. [DOI: 10.1109/CVPR.2016.445](https://doi.org/10.1109/CVPR.2016.445).
2. COLMAP. [Tutorial de reconstrucción SfM/MVS](https://colmap.github.io/tutorial.html), [CLI](https://colmap.github.io/cli.html), [instalación y Docker](https://colmap.github.io/install.html).
3. FastAPI. [Subida de archivos multipart](https://fastapi.tiangolo.com/tutorial/request-files/).
4. PyPI. [FastAPI 0.165.0](https://pypi.org/project/fastapi/0.165.0/), [Uvicorn 0.54.0](https://pypi.org/project/uvicorn/0.54.0/), [python-multipart 0.0.34](https://pypi.org/project/python-multipart/0.0.34/).
