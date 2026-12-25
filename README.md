# Archie

Archie recommends a software architecture style from a plain-text description of a system. It ranks seven styles, explains the result, and suggests components with a diagram. The language model runs locally through Ollama.

## Problem

Choosing an architecture is one of the earliest and most expensive decisions to change in a software project.

- Requirements are written in everyday language, not as architectural qualities.
- Comparing many styles by hand takes time and experience.
- The reasons behind a choice are often not recorded.
- Asking an AI chatbot gives an answer, but not a repeatable or traceable one.

## Solution

Archie divides the work between a language model and fixed rules:

| Part | Responsibility |
|---|---|
| Language model | Reads the requirements, words the explanations, and suggests components |
| Python | Scores and ranks the styles, and finds the reasons for the result |
| User | Reviews and corrects the model's reading before the ranking |

The model never chooses the architecture. The same priorities and facts always give the same ranking.

### Steps

1. **Describe:** enter the requirements or select an example.
2. **Review:** check the quality priorities and system facts that were found, and correct them if needed.
3. **Result:** see the recommended style, reasons, trade-offs, risks, runners-up, components and diagram. The result can be downloaded as a Markdown report.

## Architecture

```mermaid
flowchart TD
    user([User]) --> app["User interface<br/>app.py, frontend/"]
    app --> pipeline["Pipeline<br/>backend/pipeline.py"]
    app --> output["Diagram and report<br/>backend/diagram.py, export.py"]
    pipeline --> scoring["Scoring<br/>backend/scoring.py"]
    pipeline --> llm["LLM provider<br/>backend/llm/"]
    scoring --> knowledge[("Knowledge base<br/>knowledge/*.yaml")]
    llm --> ollama["Ollama<br/>local model"]
```

The interface, core logic and knowledge base are separate. The backend is a Python package called directly by the interface, not a separate server.

### Scoring

```
score = sum(weight × rating) / sum(weights) + sum(signal adjustments)
```

- **Weight (0–5):** importance of a quality for the system.
- **Rating (1–5):** how well a style supports that quality.
- **Signal:** a yes/no fact, such as "small team", that raises or lowers the score of certain styles.

If the top two scores differ by 0.2 or less, the result is marked as a close call and the simpler style is placed first.

**Qualities:** performance, scalability, availability, security, modifiability, testability, interoperability, simplicity.

**Styles:** layered, microservices, service-oriented (SOA), event-driven, batch-sequential, pipe-and-filter, peer-to-peer.

## Tech stack

| Technology | Purpose |
|---|---|
| Python 3.11+ | Main language |
| Streamlit | User interface |
| Ollama with `llama3.2:3b` | Local language model |
| Pydantic | Validation of model replies and YAML data |
| YAML | Knowledge base and configuration |
| Graphviz and Mermaid | Diagrams in the app and in the report |
| pytest | Tests |

## Getting started

Requires Python 3.11 or later and [Ollama](https://ollama.com/download).

```bash
git clone https://github.com/vidurukalpana/archie.git
cd archie

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

ollama pull llama3.2:3b          # about 2 GB
streamlit run app.py
```

Ollama must be running. The app opens at `http://localhost:8501`.

The model and its settings can be changed in `config.yaml`.
