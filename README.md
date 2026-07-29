# Resilience Advisor Agent

Este repositorio contiene un agente de resiliencia de ejemplo construido usando el [Strands Agent SDK](https://strandsagents.com/latest/).

Esta solución consta de 2 componentes principales:

1. Agente de IA (agent.py)
2. Chat interactivo simple que permite interactuar con el agente a través de prompts (interface.py)

## Características Principales
La solución utiliza una serie de funcionalidades que pueden ser interesantes para alguien nuevo en agentes de IA o Strands:
- El SDK de Strands
- Control sobre el LLM y sus parámetros
- La herramienta use_aws
- Uso de una herramienta personalizada
- La herramienta de documentación AWS MCP
- Gestión de sesiones

## Cómo usarlo

Instala los requisitos: `pip install -r requirements.txt`

Abre [agent.py](agent.py) y actualiza las líneas 39-42 para que correspondan con tu entorno. Ten en cuenta que la línea 42 es especialmente importante, ya que este es el nombre del bucket S3 donde se almacenarán los datos de sesión de tu agente.

Para usar el agente, inicia `agent.py` en una consola (ejemplo: `python agent.py`). En otra consola puedes llamarlo directamente con comandos como este:

```
curl -X POST http://localhost:8080/invocations \
  -H "Content-Type: application/json" \
  -d '{
    "input": {"message": "¿Qué es la inteligencia artificial?", "session-id": "504d629e-8b23-484f-b399-26af086a4f9d"}
  }'
```

Si no quieres enviar prompts a través de la línea de comandos, puedes ejecutar [interactive.py](interactive.py) en una nueva ventana de consola (ejemplo: `python interactive.py`). Si ejecutas esto, te pedirá el tag/valor/RTO/RPO de la carga de trabajo que te interesa. Después de entregar un análisis, puedes hacer preguntas de seguimiento sobre la carga de trabajo para mejorar su resiliencia.