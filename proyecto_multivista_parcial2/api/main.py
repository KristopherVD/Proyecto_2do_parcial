"""HTTP skeleton only. Reconstruction endpoint is intentionally unimplemented."""
from fastapi import FastAPI, HTTPException

app = FastAPI(
    title="Reconstrucción 3D multivista",
    version="0.1.0-design",
    description="Contrato de API para el proyecto académico. El motor aún no está conectado.",
)


@app.get("/health")
def health() -> dict[str, object]:
    """Readiness placeholder; engine_available stays false until integration."""
    return {
        "status": "ok",
        "service": "multiview-reconstruction-api",
        "engine_available": False,
    }


@app.post("/v1/reconstructions", status_code=202)
def create_reconstruction() -> None:
    """Design placeholder; multipart schema and background job are specified in docs."""
    raise HTTPException(
        status_code=501,
        detail="Contrato definido; la carga de archivos y el motor COLMAP aún no están implementados.",
    )
