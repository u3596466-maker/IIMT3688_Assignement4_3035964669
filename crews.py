from __future__ import annotations

import os
from crewai import Agent, Crew, LLM, Process, Task
from dotenv import load_dotenv

from data_tools import clean_tabular_dataset, summarize_dataset_for_analysis

load_dotenv()


def build_llm() -> LLM:
    return LLM(
        model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
        base_url=os.getenv("DEEPSEEK_API_BASE", "https://api.deepseek.com"),
        api_key=os.getenv("DEEPSEEK_API_KEY"),
    )


def build_data_cleaning_crew(llm: LLM | None = None) -> Crew:
    llm = llm or build_llm()
    cleaner = Agent(
        role="Dataset Hygiene Specialist",
        goal="Clean CSV datasets and produce a transparent cleaning report.",
        backstory=(
            "You are a data quality expert focused on duplicates, empty rows, and formatting issues."
        ),
        llm=llm,
        tools=[clean_tabular_dataset],
        verbose=True,
        allow_delegation=False,
    )

    task = Task(
        description=(
            "Clean local CSV {dataset_path} and save to {cleaned_output_path}. "
            "Use the cleaning tool and report what changed (rows before/after, duplicates removed, "
            "empty rows removed, formatting updates)."
        ),
        expected_output="A concise cleaning report grounded in tool output.",
        agent=cleaner,
    )

    return Crew(
        name="data_cleaning_crew",
        agents=[cleaner],
        tasks=[task],
        process=Process.sequential,
        verbose=True,
    )


def build_data_analytics_crew(llm: LLM | None = None) -> Crew:
    llm = llm or build_llm()
    analyst = Agent(
        role="Climate Data Analyst",
        goal="Extract climate change factors driving temperature trends and provide actions.",
        backstory=(
            "You analyze cleaned climate datasets and convert findings into practical recommendations."
        ),
        llm=llm,
        tools=[summarize_dataset_for_analysis],
        verbose=True,
        allow_delegation=False,
    )

    task = Task(
        description=(
            "Given prior cleaning report:\n{previous_result}\n\n"
            "Analyze cleaned CSV at {cleaned_dataset_path}. "
            "Identify top factors linked to temperature trends and give actionable recommendations."
        ),
        expected_output=(
            "A final analysis of factors leading to temperature trends with actionable suggestions."
        ),
        agent=analyst,
    )

    return Crew(
        name="data_analytics_crew",
        agents=[analyst],
        tasks=[task],
        process=Process.sequential,
        verbose=True,
    )


def build_default_crews() -> list[Crew]:
    llm = build_llm()
    return [
        build_data_cleaning_crew(llm=llm),
        build_data_analytics_crew(llm=llm),
    ]
