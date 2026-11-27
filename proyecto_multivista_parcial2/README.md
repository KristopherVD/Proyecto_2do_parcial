# Reconstrucción 3D multivista · Parcial 2

Esqueleto de diseño para reconstruir objetos o escenas 3D a partir de varias fotografías. Esta entrega define metodología, arquitectura, pipeline, API y entorno. **No contiene una implementación funcional de reconstrucción.**

## Decisión técnica

Se propone COLMAP como línea base: Structure from Motion (SfM) estima poses de cámara y geometría dispersa; Multi-View Stereo (MVS) con PatchMatch estima mapas de profundidad y los fusiona en una nube de puntos densa. El contenedor oficial de COLMAP ofrece la ruta para cómputo CUDA. La API FastAPI recibirá las imágenes y orquestará un trabajo asíncrono cuando se implemente el motor.

## Estructura

```text
proyecto_multivista_parcial2/
├── api/                 # Contrato y capa HTTP
├── data/
│   ├── raw/              # Capturas originales, fuera de Git
│   ├── processed/        # Imágenes normalizadas y resultados intermedios
│   └── annotations/      # Manifiestos, poses y verdad terreno
├── docs/                 # Diagramas y especificaciones
├── models/               # Pesos/configuraciones (COLMAP no requiere pesos propios)
├── notebooks/            # Exploración reproducible
├── src/
│   ├── capture/          # Validación y manifiesto de captura
│   ├── preprocessing/    # Orientación, resolución y control de calidad
│   ├── reconstruction/   # Adaptador futuro a COLMAP SfM/MVS
│   └── evaluation/       # Métricas geométricas y computacionales
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── METODOLOGIA_Y_ARQUITECTURA.md
```

## Entorno

Requiere Docker Desktop con backend Linux. La imagen oficial CUDA de COLMAP es grande y la reconstrucción densa se beneficia de una GPU NVIDIA compatible. Para la fase de diseño no se descarga ni ejecuta el contenedor.

```powershell
Copy-Item .env.example .env
docker compose build
docker compose up
```

Para habilitar GPU NVIDIA con NVIDIA Container Toolkit instalado, combina el archivo opcional:

```powershell
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up --build
```

API local: `http://localhost:8000/docs`. Para otro equipo en la misma red, usar `http://IP_DEL_SERVIDOR:8000/docs`; permitir TCP 8000 en el firewall de la red privada. No exponer este servicio sin autenticación fuera de la LAN.

## Contrato API resumido

- `POST /v1/reconstructions` (`multipart/form-data`): varias imágenes, alias de conjunto y opciones limitadas; respuesta `202` con `job_id`.
- `GET /v1/reconstructions/{job_id}`: estado y resumen de reconstrucción.
- `GET /v1/reconstructions/{job_id}/model`: descarga PLY cuando el trabajo termine.
- `GET /health`: disponibilidad del proceso.

La especificación completa, supuestos de captura, métricas y diagramas están en [METODOLOGIA_Y_ARQUITECTURA.md](METODOLOGIA_Y_ARQUITECTURA.md).

## Limitaciones planificadas

La calidad cae con poco solapamiento, desenfoque, superficies sin textura, reflejos, objetos móviles y cambios de iluminación. El tamaño del conjunto y la resolución elevan tiempo, RAM y memoria GPU. La reconstrucción puede quedar a escala y orientación arbitrarias sin referencias métricas; se planea incluir un objeto de escala o calibración para experimentos controlados.

## Fuentes técnicas

- COLMAP, [tutorial SfM/MVS](https://colmap.github.io/tutorial.html), [CLI](https://colmap.github.io/cli.html) y [instalación Docker](https://colmap.github.io/install.html).
- FastAPI, [carga de archivos multipart](https://fastapi.tiangolo.com/tutorial/request-files/).
