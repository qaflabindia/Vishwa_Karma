# VishwaKarma

VishwaKarma is a standalone desktop application for Lakman Ontology Strategy Mapping. It transforms raw strategy or context into a structured 4x5x3 matrix and an actionable execution plan.

## Features

- **End-to-End Workflow**: Intent Diagnosis -> Scope Definition -> Matrix Generation -> Validation -> Planning.
- **Provider Agnostic LLM**: Support for OpenAI, Claude, and Offline Stub modes.
- **Local Persistence**: All data stored locally in SQLite.
- **Multi-format Export**: Export to XLSX and JSON.
- **Async Execution**: UI remains responsive during LLM calls.

## Installation

1. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Application

```bash
python -m venv venv
source venv/bin/activate
export PYTHONPATH=$PYTHONPATH:$(pwd)
python app/main.py
```

## Building Standalone Executable

Using PyInstaller:

```bash
pyinstaller --noconfirm --onedir --windowed --name "VishwaKarma" \
    --add-data "app/fixtures:app/fixtures" \
    app/main.py
```

## Project Structure

- `app/ui/`: PySide6 screens and components.
- `app/controllers/`: Workflow state machine and logic controllers.
- `app/models/`: Pydantic schemas and database layer.
- `app/providers/`: LLM integration layers.
- `app/services/`: Export and background services.
- `app/fixtures/`: Offline deterministic data for demo mode.

## Testing

Run tests with pytest:
```bash
pytest tests/
```
