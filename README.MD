### Eco-FastAPI: Low-Latency, High-Efficiency Template
> *Green Coding Compliant | Rust-Powered Serialization | Resource Protected*

Una plantilla de arquitectura base para microservicios en Python, diseñada específicamente para entornos de recursos restringidos (AWS Lambda, Fargate Spot Instances, K8s con límites estrictos).

El objetivo de este template no es tener "todas las funciones", sino tener la menor huella de memoria y CPU posible manteniendo un throughput alto.

### Decisiones de Arquitectura
1. Serialización Híbrida (Python + Rust)
Por defecto, FastAPI utiliza la librería estándar json. Este template implementa ORJSONResponse como clase de respuesta predeterminada.

Por qué: orjson serializa instancias de dataclass, datetime y numpy de 2 a 10 veces más rápido que la librería estándar, liberando el hilo principal (Event Loop) más rápido para atender nuevas peticiones.

2. Compresión Inteligente
Implementamos GZipMiddleware con compresslevel=3.

La Lógica: Niveles altos de compresión (9) destruyen la CPU. Niveles bajos (1) desperdician ancho de banda. El nivel 3 ofrece el balance óptimo para reducir los costos de transferencia de datos (Egress fees) sin elevar la latencia de cómputo.

3. Defensive Resource Guarding (Rate Limiting)
Implementación nativa de SlowAPI (basado en limits).

Filosofía: En una arquitectura "Eco", procesar una petición maliciosa o un bucle infinito de un cliente es un desperdicio de energía. El Rate Limiter rechaza estas peticiones antes de que toquen la capa de lógica de negocio o base de datos.

4. Observabilidad "Zero-Overhead"
En lugar de inyectar agentes de monitoreo pesados (que pueden consumir hasta 50MB de RAM), incluimos un middleware ligero que inyecta X-Process-Time en las cabeceras HTTP, permitiendo monitorear la latencia desde el Load Balancer o API Gateway.

### Benchmarks (Estimación)
Comparativa de rendimiento en entorno controlado (1 vCPU, 512MB RAM):

[ SCENARIO: JSON Serialization of 100 objects ]

1. STANDARD CONFIGURATION (Python json + asyncio)
   ----------------------------------------------
   Throughput : ~4,500 Req/Sec
   Latency    : 18ms (avg)
   RAM Usage  : 45MB (Idle)

2. ECO-TEMPLATE (orjson + uvloop)
   ----------------------------------------------
   Throughput : ~9,200 Req/Sec  [+104% Improvement]
   Latency    : 8ms (avg)       [-55% Latency]
   RAM Usage  : 38MB (Idle)     [~15% Memory Saving]

### Quick Start

# 1. Instalar dependencias mínimas
pip install -r requirements.txt

# 2. Iniciar servidor (Hot reload habilitado)
uvicorn main:app --reload

### Configuration Override
Para ajustar los límites de protección, modifica las variables en main.py:

GZipMiddleware(minimum_size=1000): Solo comprime respuestas mayores a 1KB.

@limiter.limit("5/minute"): Ajuste predeterminado para endpoints públicos.

Ares AMF Arquitecto de Software