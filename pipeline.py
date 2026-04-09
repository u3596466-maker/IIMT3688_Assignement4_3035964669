from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

from crews import build_default_crews


class MockCrew:
    """Minimal kickoff-compatible crew for offline example runs."""

    def __init__(self, name: str, response: str) -> None:
        self.name = name
        self.response = response

    def kickoff(self, inputs: dict[str, Any] | None = None) -> str:
        _ = inputs
        return self.response


def run_pipeline(
    crews: list[Any],
    checkpoint_path: str | Path = "checkpoint.json",
    initial_inputs: dict[str, Any] | None = None,
    retries: int = 3,
    base_delay_seconds: int = 2,
) -> dict[str, str]:
    """Execute crews sequentially with retry + checkpoint resume."""
    checkpoint = Path(checkpoint_path)
    state: dict[str, str] = {}
    if checkpoint.is_file():
        state = json.loads(checkpoint.read_text(encoding="utf-8"))

    current_input: dict[str, Any] = dict(initial_inputs or {})

    for i, crew in enumerate(crews):
        stage = f"stage_{i}"
        print(f"[{stage}] started")

        if stage in state:
            print(f"[{stage}] skipped (checkpoint hit)")
            current_input = {**current_input, "previous_result": state[stage]}
            continue

        for attempt in range(retries):
            try:
                result = crew.kickoff(inputs=current_input)
                text = str(result)
                state[stage] = text
                checkpoint.write_text(json.dumps(state, indent=2), encoding="utf-8")
                current_input = {**current_input, "previous_result": text}
                print(f"[{stage}] completed")
                break
            except Exception as exc:
                print(f"[{stage}] failed attempt {attempt + 1}/{retries}: {exc}")
                if attempt == retries - 1:
                    print(f"[{stage}] failed (retries exhausted)")
                    raise RuntimeError(f"{stage} failed after {retries} retries") from exc
                time.sleep(base_delay_seconds**attempt)

    return state


def run_climate_pipeline(
    dataset_path: str | Path = "ClimateChange.csv",
    cleaned_output_path: str | Path = "ClimateChange_cleaned.csv",
    checkpoint_path: str | Path = "checkpoint.json",
) -> dict[str, str]:
    dataset_path = str(Path(dataset_path).resolve())
    cleaned_output_path = str(Path(cleaned_output_path).resolve())

    inputs = {
        "dataset_path": dataset_path,
        "cleaned_output_path": cleaned_output_path,
        "cleaned_dataset_path": cleaned_output_path,
    }

    crews = build_default_crews()
    return run_pipeline(crews=crews, checkpoint_path=checkpoint_path, initial_inputs=inputs)


def run_mock_pipeline(checkpoint_path: str | Path = "checkpoint.json") -> dict[str, str]:
    """Offline successful run that generates checkpoint/output deliverables."""
    crews: list[Any] = [
        MockCrew(
            "data_cleaning_crew",
            "Cleaned ClimateChange.csv: removed duplicates/empty rows, normalized headers.",
        ),
        MockCrew(
            "data_analytics_crew",
            (
                "Top temperature trend factors: CO2, CH4, N2O, and CFC concentrations "
                "show strongest positive association; aerosols show a cooling influence. "
                "Actions: prioritize GHG reduction, monitor aerosol policy impacts, and "
                "track ENSO variability for short-term planning."
            ),
        ),
    ]
    inputs = {
        "dataset_path": str(Path("ClimateChange.csv").resolve()),
        "cleaned_output_path": str(Path("ClimateChange_cleaned.csv").resolve()),
        "cleaned_dataset_path": str(Path("ClimateChange_cleaned.csv").resolve()),
    }
    return run_pipeline(crews=crews, checkpoint_path=checkpoint_path, initial_inputs=inputs)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run sequential CrewAI climate pipeline")
    parser.add_argument("--dataset", default="ClimateChange.csv")
    parser.add_argument("--cleaned", default="ClimateChange_cleaned.csv")
    parser.add_argument("--checkpoint", default="checkpoint.json")
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Run an offline mock pipeline to produce example deliverables.",
    )
    args = parser.parse_args()

    if args.mock:
        final_state = run_mock_pipeline(checkpoint_path=args.checkpoint)
    else:
        final_state = run_climate_pipeline(
            dataset_path=args.dataset,
            cleaned_output_path=args.cleaned,
            checkpoint_path=args.checkpoint,
        )
    print("Pipeline finished. Stage keys:", list(final_state.keys()))


if __name__ == "__main__":
    main()
