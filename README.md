# Multi-Agent Research Orchestrator

[![CI](https://github.com/madezdev/ai-coder-house-multi-agent-orchestrator/actions/workflows/ci.yml/badge.svg)](https://github.com/madezdev/ai-coder-house-multi-agent-orchestrator/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/LangGraph-1.3.4-1C3C3C.svg)](https://pypi.org/project/langgraph/)

Prototipo funcional de un orquestador jerárquico para investigación, análisis cuantitativo, validación y síntesis. El sistema recibe una única solicitud, delega trabajo especializado, conserva los aportes en un estado compartido y finaliza solamente cuando el supervisor verifica que la evidencia y los cálculos cumplen la rúbrica.

No requiere API keys ni servicios pagos. La demostración usa un corpus local versionado con enlaces a las fuentes de referencia.

## Arquitectura

```mermaid
flowchart TD
    START([START]) --> S[Supervisor]
    S -->|falta evidencia| R[Investigador]
    R --> S
    S -->|evidencia suficiente| A[Analista]
    A --> S
    S -->|análisis válido| Y[Sintetizador]
    Y --> S
    S -->|tarea completa| END([END])
```

La topología es jerárquica porque una única autoridad controla el avance, aplica criterios de suficiencia y evita que los especialistas se invoquen entre sí sin supervisión. Cada especialista recibe solo el contexto que necesita:

- **Investigador:** consulta la herramienta `search_knowledge_base` y devuelve evidencia estructurada con fuente, país, métrica, valor, unidad y año.
- **Analista:** utiliza `compare_markets` para normalizar métricas, aplicar pesos y producir un ranking reproducible.
- **Sintetizador:** consolida el resultado final y preserva la trazabilidad de las fuentes.
- **Supervisor:** decide el siguiente nodo mediante `Literal`, valida cobertura y cálculos, solicita refinamiento si corresponde y aplica un límite de pasos.

## Estado compartido

`OrchestratorState` hereda de `MessagesState` y agrega campos de dominio:

| Campo | Propósito |
| --- | --- |
| `next_agent` | Decisión de enrutamiento del supervisor |
| `evidence` | Registros recuperados por el investigador |
| `analysis` | Métricas normalizadas, puntajes y ranking |
| `contributions` | Aportes identificados por agente e iteración |
| `validation_errors` | Faltantes detectados por la rúbrica |
| `routing_history` | Traza completa de delegación |
| `step_count` / `max_steps` | Condición de parada ante ciclos |
| `task_completed` | Condición explícita de finalización |

Las listas de contribuciones y rutas usan reducers, por lo que cada nodo agrega información sin sobrescribir el historial anterior.

## Resolución de conflictos

El supervisor no acepta una conclusión por autoridad del especialista. La investigación debe aportar al menos dos países con las tres métricas requeridas y fuentes válidas. El análisis debe declarar que está completo e incluir ranking y puntajes. Si una condición falla, el supervisor devuelve la tarea al especialista correspondiente con una nota de refinamiento. `max_steps` actúa como corte de seguridad para impedir un supervisor infinito.

## Estructura

```text
.
├── agents/
│   ├── analyst_agent.py
│   └── research_agent.py
├── data/
│   └── energy_markets.json
├── docs/
│   └── graph.mmd
├── notebooks/
│   └── delegation_demo.ipynb
├── scripts/
│   └── render_graph.py
├── tests/
│   ├── test_graph.py
│   └── test_tools.py
├── graph.py
├── main.py
├── state.py
└── pyproject.toml
```

## Instalación

Requiere Python 3.11 a 3.14 y [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/madezdev/ai-coder-house-multi-agent-orchestrator.git
cd ai-coder-house-multi-agent-orchestrator
uv sync --all-groups
```

## Ejecución

Demo incluida:

```bash
uv run python main.py --demo
```

Salida estructurada:

```bash
uv run python main.py --demo --json
```

Consulta propia:

```bash
uv run python main.py "Compará Argentina y Chile y recomendá el mercado más atractivo"
```

La traza esperada para la demo es:

```text
supervisor:researcher → researcher → supervisor:analyst → analyst → supervisor:synthesizer → synthesizer → supervisor:finish
```

## Validación

```bash
uv run ruff check .
uv run python -m pytest
uv run python main.py --demo --json
```

El notebook [`notebooks/delegation_demo.ipynb`](notebooks/delegation_demo.ipynb) muestra la ejecución, la ruta elegida y los aportes independientes de cada especialista.

## Datos de demostración

`data/energy_markets.json` funciona como una base local de evidencia para que el flujo sea reproducible y no dependa de conectividad. Los valores están versionados para la práctica y cada registro mantiene el enlace de su fuente de referencia. Para uso productivo, la herramienta de investigación puede reemplazarse por Tavily, una base vectorial o una API institucional sin modificar la topología del grafo.

## Licencia

MIT.

