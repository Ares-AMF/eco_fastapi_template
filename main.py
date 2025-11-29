from fastapi import FastAPI, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import ORJSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import time
import os
import psutil

# 1. ARQUITECTURA: Rate Limiting en memoria
# Prevenimos el abuso de recursos antes de procesar lógica pesada.
limiter = Limiter(key_func=get_remote_address)

# 2. OPTIMIZACIÓN: ORJSONResponse por defecto
# Usamos 'orjson' (Rust) en lugar del json de Python.
# Esto reduce el tiempo de serialización en un ~30-50% y ahorra CPU.
app = FastAPI(
    title="Eco-Friendly API Template",
    default_response_class=ORJSONResponse,
    docs_url=None, # Desactivado en prod para ahorrar RAM (opcional)
    redoc_url=None
)

# 3. MIDDLEWARE: Compresión Gzip
# Comprimimos respuestas > 1000 bytes. 
# Nivel 3 es el "sweet spot" entre ahorro de ancho de banda y uso de CPU.
app.add_middleware(GZipMiddleware, minimum_size=1000, compresslevel=3)

# Configurar el manejador de excepciones del Limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """
    Monitoreo de latencia en tiempo real inyectado en headers.
    Sin necesidad de agentes externos pesados como NewRelic para métricas básicas.
    """
    start_time = time.perf_counter()
    response = await call_next(request)
    process_time = time.perf_counter() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response

@app.get("/health", tags=["System"])
@limiter.limit("5/minute") # Protección contra spam en endpoints públicos
async def health_check(request: Request):
    """
    Endpoint de diagnóstico que muestra el consumo real de RAM del contenedor.
    """
    process = psutil.Process(os.getpid())
    memory_usage_mb = process.memory_info().rss / 1024 / 1024
    
    return {
        "status": "active",
        "mode": "eco-performance",
        "ram_usage_mb": round(memory_usage_mb, 2),
        "serialization": "orjson (Rust-powered)"
    }

# Entry point para desarrollo
if __name__ == "__main__":
    import uvicorn
    import platform
    
    # Lógica de "Senior": Detección de entorno
    # En Windows usamos el loop por defecto (Proactor).
    # En Linux intentamos forzar uvloop para máximo rendimiento.
    if platform.system() != "Windows":
        try:
            import uvloop
            # No necesitamos hacer uvloop.install() explícitamente si usamos uvicorn,
            # pero documentarlo aquí deja claro la intención.
            print(" Running on Linux/Mac: UVLOOP enabled for max performance")
        except ImportError:
            print(" UVLOOP not found, falling back to standard asyncio")
    else:
        print("Running on Windows: Using standard ProactorEventLoop")

    # Uvicorn detectará automáticamente uvloop si está instalado (en Linux)
    # y usará asyncio estándar si no lo está (en Windows).
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")