import json, os
from pathlib import Path
import pandas as pd
from crewai import Agent, Crew, Process, Task, LLM
from crewai.tools import tool
from dotenv import load_dotenv

load_dotenv()
CSV_PATH = "lending_club_loan_data.csv"

@tool("load_and_profile_csv")
def load_and_profile_csv(file_path: str) -> str:
    """Load CSV and return profile summary as JSON."""
    return _load_and_profile_csv(file_path)

def _load_and_profile_csv(file_path: str) -> str:
    """Internal helper for deterministic fallback."""
    path = Path(file_path)
    if not path.exists():
        return json.dumps({"error": f"File not found: {file_path}"})
    df = pd.read_csv(path)
    return json.dumps({
        "rows": int(df.shape[0]),
        "cols": int(df.shape[1]),
        "target_column_present": "loan_status" in df.columns,
        "top_missing_columns": df.isna().sum().sort_values(ascending=False).head(8).astype(int).to_dict(),
    })

@tool("default_risk_summary")
def default_risk_summary(file_path: str) -> str:
    """Compute default proxy metrics from loan_status labels."""
    return _default_risk_summary(file_path)

def _default_risk_summary(file_path: str) -> str:
    """Internal helper for deterministic fallback."""
    df = pd.read_csv(file_path)
    status = df.get("loan_status", pd.Series([], dtype="object")).astype(str)
    bad = status.isin({"Charged Off", "Default", "Late (31-120 days)", "Late (16-30 days)"})
    return json.dumps({
        "records": int(len(df)),
        "default_rate_proxy": round(float(bad.mean()), 4) if len(df) else 0.0,
        "top_statuses": status.value_counts().head(6).to_dict(),
    })

def build_crew() -> Crew:
    llm = LLM(
        model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
        base_url=os.getenv("DEEPSEEK_API_BASE", "https://api.deepseek.com"),
        api_key=os.getenv("DEEPSEEK_API_KEY"),
    )

    researcher = Agent(
        role="Loan Risk Researcher",
        goal="Research the dataset and identify default-related patterns from the CSV input.",
        backstory="A banking research specialist who quickly turns raw loan data into risk signals.",
        llm=llm,
        verbose=True,
        allow_delegation=False,
        tools=[load_and_profile_csv, default_risk_summary],
    )
    analyst = Agent(
        role="Credit Risk Analyst",
        goal="Assess data quality and leakage risks before any predictive modeling.",
        backstory="A credit analytics reviewer focused on robust data assumptions and measurable guardrails.",
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )
    writer = Agent(
        role="Risk Report Writer",
        goal="Produce a clear, decision-ready summary for lending stakeholders.",
        backstory="A committee-facing risk communicator who converts analysis into practical policy recommendations.",
        llm=llm,
        verbose=True,
        allow_delegation=False,
    )
    task1 = Task(
        description="Use tools `load_and_profile_csv` and `default_risk_summary` on {csv_path}. Research default trends for topic {topic} and output JSON with profile, risk insights, and underwriting actions.",
        expected_output="JSON: dataset_profile, default_insights, top_risk_drivers, actions.",
        agent=researcher,
    )
    task2 = Task(
        description="Analyze Task 1 output and provide quality risks, leakage flags, and preprocessing guardrails in JSON.",
        expected_output="JSON: quality_risks, leakage_flags, required_guardrails.",
        agent=analyst,
        context=[task1],
    )
    task3 = Task(
        description="Use Task 1 and Task 2 outputs to write a final markdown report with executive summary, controls, and next steps.",
        expected_output="Markdown report with summary, controls, and next steps.",
        agent=writer,
        context=[task1, task2],
    )
    return Crew(
        agents=[researcher, analyst, writer],
        tasks=[task1, task2, task3],
        process=Process.sequential,
        verbose=True,
    )

def run_local_fallback():
    print("LLM unavailable. Running deterministic local fallback.\n")
    print("Process: Process.sequential")
    print("Tasks: 3")
    print("\n[Task 1 | Bank Credit Risk Analyst] Starting")
    print("Action: load_and_profile_csv")
    p = json.loads(_load_and_profile_csv(CSV_PATH))
    print("Action: default_risk_summary")
    r = json.loads(_default_risk_summary(CSV_PATH))
    task1 = {"dataset_profile": p, "default_insights": r}
    print("Task 1 completed.\n")
    print("[Task 2 | Loan Data Integrity Auditor] Starting")
    risks = []
    if not p.get("target_column_present"): risks.append("Missing target: loan_status")
    if any(v > 0 for v in p["top_missing_columns"].values()): risks.append("Missingness requires imputation policy")
    task2 = {
        "quality_risks": risks or ["No blocking quality issues found"],
        "leakage_flags": ["Exclude post-origination outcomes", "Use time-based split"],
        "required_guardrails": ["Consistent preprocessing", "Document target definition"],
    }
    print("Task 2 completed.\n")
    print("[Task 3 | Model Compliance and Fairness Reviewer] Starting")
    final = "\n".join([
        "# Lending Risk Crew Final Report", "", "## Executive Summary",
        f"- Records analyzed: {r['records']}", f"- Observed default-rate proxy: {r['default_rate_proxy']:.2%}",
        "## Data/Governance Findings", f"- Quality risks: {', '.join(task2['quality_risks'])}",
        f"- Leakage controls: {', '.join(task2['leakage_flags'])}",
        "## Recommended Actions", "- Tighten underwriting in high-risk segments",
        "- Add monthly drift monitoring", "- Run fairness checks before deployment",
    ])
    print("Task 3 completed.")
    print("\n===== FINAL RESULT =====\n")
    print(final)

if __name__ == "__main__":
    force_local = os.getenv("FORCE_LOCAL_FALLBACK", "0") == "1"
    if os.getenv("DEEPSEEK_API_KEY") and not force_local:
        try:
            result = build_crew().kickoff(
                inputs={"topic": "default likelihood in lending club portfolio", "csv_path": CSV_PATH}
            )
            print("\n===== FINAL RESULT =====\n")
            print(result)
        except Exception as exc:
            print(f"LLM run failed: {exc}")
            run_local_fallback()
    else:
        run_local_fallback()
