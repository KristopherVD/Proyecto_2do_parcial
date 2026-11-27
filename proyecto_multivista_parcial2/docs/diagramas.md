# Diagramas del sistema

Los diagramas editables están en Mermaid; se pueden visualizar en GitHub, VS Code con extensión Mermaid o cualquier visor compatible.

## Flujo metodológico

```mermaid
flowchart LR
    A[Captura o lote de fotos RGB] --> B[Validar archivos, EXIF y conjunto]
    B --> C[Normalizar orientación y resolución]
    C --> D[Características y descriptores]
    D --> E[Emparejar vistas y geometría epipolar]
    E --> F[SfM: poses y nube dispersa]
    F --> G{Control de calidad}
    G -->|registro insuficiente| H[Diagnóstico: capturar más vistas]
    G -->|aceptable| I[Undistort y workspace]
    I --> J[MVS PatchMatch: mapas de profundidad]
    J --> K[Fusión: nube densa PLY]
    K --> L[Mallado opcional]
    L --> M[Evaluación geométrica y computacional]
    M --> N[Artefactos y resumen JSON]
```

## Arquitectura de red local

```mermaid
flowchart LR
    C[Cliente web / Postman] -->|POST multipart con imágenes| API[FastAPI en Docker]
    API --> V[Validación y job_id]
    V --> Q[Cola y almacenamiento local]
    Q --> S[SfM COLMAP]
    S --> M[MVS PatchMatch y fusión]
    M --> O[Nube PLY y métricas]
    API -->|JSON 202 y URL de estado| C
    C -->|GET estado o modelo| API
```

Las decisiones, transformaciones, parámetros y contrato de endpoints se detallan en [../METODOLOGIA_Y_ARQUITECTURA.md](../METODOLOGIA_Y_ARQUITECTURA.md).
