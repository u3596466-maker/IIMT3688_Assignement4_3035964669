# CrewAI Climate Pipeline

## Pipeline stages
- **Stage 0 (`data_cleaning_crew`)**: cleans the input CSV by removing duplicate rows, dropping all-empty rows, and normalizing formatting.
- **Stage 1 (`data_analytics_crew`)**: profiles the cleaned CSV and outputs climate-change factors linked to temperature trends with actionable suggestions.

## Deliverables
- `pipeline.py`: orchestrator implementation (sequence, retry, checkpoint, resume).
- `crews.py`: CrewAI definitions (agents, tasks, crews).
- `checkpoint.json`: example successful checkpoint (generated from a successful run).
- `output.txt`: full execution log for the successful run.
- `README.md`: this guide.
- `prompt-log.md`: chat transcript log.
- `requirements.txt`: dependencies.

## How to run
1. Install dependencies:
   - `pip install -r requirements.txt`
2. Configure `.env` with DeepSeek:
   - `DEEPSEEK_API_KEY=...`
   - `DEEPSEEK_MODEL=deepseek-chat`
   - `DEEPSEEK_API_BASE=https://api.deepseek.com`
3. Real pipeline run:
   - `python pipeline.py --dataset ClimateChange.csv --cleaned ClimateChange_cleaned.csv --checkpoint checkpoint.json`

## How to resume after failure
- Each successful stage writes output to `checkpoint.json`.
- Re-run with the same checkpoint path; completed stages are skipped automatically.
- The skipped stage output is injected as `previous_result` for downstream stages.

## Example run used for deliverables
Because hosted LLM credits can fail at runtime, an offline success mode is included to generate reproducible deliverables:
- `python pipeline.py --mock --checkpoint checkpoint.json > output.txt`

This produces a successful end-to-end execution log and checkpoint structure, while the same orchestrator logic is used for real runs.

## Challenges and solutions
- **LLM availability/credits**: added checkpoint+resume and a mock mode for reproducible successful artifacts.
- **Stage-to-stage handoff reliability**: preserved original CSV inputs while appending `previous_result` after each stage.
- **Failure handling**: bounded retries and clear stage status logging (`started`, `completed`, `failed`).
