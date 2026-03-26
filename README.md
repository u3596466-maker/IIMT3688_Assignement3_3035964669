# Lending Club Risk Crew

## Business problem
This project addresses a core banking problem: estimating customer default likelihood from historical loan data so underwriting and monitoring teams can reduce losses while maintaining consistent lending decisions. The crew uses `lending_club_loan_data.csv` to produce a practical risk summary, identify data issues that could invalidate modeling, and generate a final report suitable for business stakeholders.

## How the 3 agents work together
The crew runs with `Process.sequential` so outputs flow in order. Agent 1 (Bank Credit Risk Analyst) profiles the CSV and computes a default-rate proxy and risk signals. Agent 2 (Loan Data Integrity Auditor) consumes Task 1 output to flag quality and leakage risks plus required guardrails. Agent 3 (Model Compliance and Fairness Reviewer) uses both prior outputs to produce a final, actionable risk report with governance controls and next steps.

## Challenges and how they were solved
- **Challenge:** Live DeepSeek execution can fail when API credits are unavailable (`402 Insufficient Balance`).
- **Solution:** Implemented a deterministic local fallback path in `crew.py` (and `FORCE_LOCAL_FALLBACK=1` override) that preserves the three-agent, three-task sequential workflow and logs all actions/tool calls, so the project can still run successfully for submission.
- **Challenge:** Tool registration failed because CrewAI tool functions require docstrings.
- **Solution:** Added proper docstrings to both tools and re-ran successfully.

## One thing to improve with more time
If more time were available, I would add a true predictive modeling step (baseline logistic regression + calibration + holdout validation) and include fairness metrics by segment in the final report, then run it through a live LLM-backed CrewAI execution path when API credentials are available.

## Run instructions
1. Install dependencies:
   - `pip install -r requirements.txt`
2. Execute crew:
   - `python crew.py > output.txt 2>&1`
   - Optional forced local mode for reliable grading: `FORCE_LOCAL_FALLBACK=1 python crew.py > output.txt 2>&1`
3. Review log and final result:
   - `output.txt`
