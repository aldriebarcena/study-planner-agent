# Study Planner Agent

A study-planning agent that converts student tasks, deadlines, availability, and scheduling preferences into a validated weekly study schedule.

The system uses an LLM to generate candidate schedules, then applies deterministic Python validation before returning a result to the user.

## Overview

Students often need to balance multiple assignments, exams, and limited study availability. This project provides an agentic study planner that takes structured student input and generates a schedule while enforcing hard scheduling constraints.

The core design separates flexible planning from correctness:

- The LLM proposes a candidate study schedule.
- Deterministic validators verify that the schedule is valid.
- If validation fails, the planner sends feedback to the model and requests a revision.
- If the workload is impossible, the system returns an infeasible result instead of producing an invalid schedule.

## Architecture

    User
      |
      v
    Next.js Frontend
      |
      v
    FastAPI Backend
      |
      v
    Workload Feasibility Check
      |
      v
    Prompt Builder
      |
      v
    NRP Language Model
      |
      v
    Candidate Schedule
      |
      v
    Schedule Parser
      |
      v
    Deterministic Validators
      |-- Deadline validation
      |-- Availability validation
      |-- Completion validation
      `-- Overlap validation
      |
      v
    Valid?
      |-- No --> Validation feedback --> LLM revision
      |
      `-- Yes
            |
            v
    Schedule + Execution Metadata
            |
            v
    Weekly Calendar

## Agent Workflow

The planner follows an iterative generation and validation loop.

1. The user enters tasks, deadlines, estimated study time, priority, availability, and optional scheduling preferences.
2. The frontend sends the structured input to the FastAPI backend.
3. The backend does a deterministic workload feasibility check.
4. If the workload is feasible, the planner creates a prompt for the LLM.
5. The model creates a candidate schedule.
6. The schedule is parsed into the project schedule schema.
7. Deterministic validators check the candidate.
8. If validation fails, the errors are turned into feedback and included in another model request.
9. The process continues until the schedule passes validation or the maximum number of attempts is reached.
10. The final schedule and execution metadata are returned to the frontend.

## Hard Constraints

- Study sessions must be before task deadlines.
- Study sessions must be inside the user's availability.
- Each task must receive its required total study time.
- Study sessions must not overlap.

## Scheduling Preferences

The planner also supports soft scheduling preferences:

- Preferred study period:
  - morning
  - afternoon
  - evening
  - any
- Preferred session length
- Minimum break length
- Spreading study sessions across multiple days

These preferences guide schedule generation but don't override the hard constraints.

## Workload Feasibility

Before calling the LLM, the backend checks whether the requested workload can fit into the available time before the required deadlines.

If the workload is impossible, the system returns an infeasible response instead of asking the model to create a schedule that cannot satisfy the constraints.

## Execution Metadata

Successful planner responses include extra execution metadata:

- Number of attempts
- Number of revisions
- Validator failures
- Format failures

This information helps evaluate planner reliability and understand when the revision loop was required.

## Schedule Quality Evaluation

In addition to hard-constraint validation, the project includes deterministic schedule-quality scoring:

- Priority ordering
- Preferred study period
- Preferred session duration
- Break handling
- Deadline buffer
- Spreading tasks across days
- Session fragmentation

## Responsible AI

A primary reliability risk is that an LLM may produce a schedule that appears reasonable but is invalid.

The project lowers this risk using deterministic parsing, validation, and revision.

A Responsible AI evaluation compares:

- An unguarded single-generation baseline
- The production validation and revision pipeline

The evaluation measures valid-output rate, format failures, hard-constraint violations, and required revisions.

## Technology Stack

### Frontend

- Next.js
- React
- TypeScript
- CSS

### Backend

- Python
- FastAPI
- Pydantic

### Model

The planner uses an OpenAI-compatible NRP endpoint.

Default configuration:

    Model: gpt-oss
    API Base: https://ellm.nrp-nautilus.io/v1

## Running the Application

### 1. Create and activate a Python environment

Example:

    python -m venv .venv
    source .venv/bin/activate

Install the project dependencies according to the repository's Python configuration.

### 2. Configure the model

Set the required environment variables:

    export NRP_API_KEY="YOUR_API_KEY"
    export NRP_MODEL="gpt-oss"
    export NRP_API_BASE="https://ellm.nrp-nautilus.io/v1"

### 3. Start the backend

From the repository root:

    uvicorn study_planner.api.app:app --reload

The backend runs at:

    http://127.0.0.1:8000

Health check:

    http://127.0.0.1:8000/health

FastAPI documentation:

    http://127.0.0.1:8000/docs

### 4. Start the frontend

In a second terminal:

    cd frontend
    npm install
    npm run dev

Open:

    http://localhost:3000

## Running Tests

Run the Study Planner test suite from the repository root:

    pytest tests/study_planner -q

## Evaluation

The project includes deterministic planner evaluation cases under:

    eval_cases/

The evaluation infrastructure is located under:

    study_planner/eval/

## Responsible AI Evaluation

Run the baseline-versus-mitigation evaluation with:

    PYTHONPATH=. python scripts/run_responsible_ai_evaluation.py

Results are saved under:

    study_planner/eval/results/

## Project Structure

    study-planner-agent/
    |
    |-- frontend/
    |   `-- Next.js web interface
    |
    |-- study_planner/
    |   |-- api/
    |   |   `-- FastAPI application and API schemas
    |   |
    |   |-- eval/
    |   |   `-- evaluation and quality metrics
    |   |
    |   |-- input/
    |   |   `-- structured input parsing
    |   |
    |   |-- output/
    |   |   `-- schedule parsing and formatting
    |   |
    |   |-- schemas/
    |   |   `-- task, schedule, availability, and metadata models
    |   |
    |   |-- tools/
    |   |   `-- deterministic scheduling validators
    |   |
    |   |-- agent.py
    |   |-- loop.py
    |   `-- model.py
    |
    |-- eval_cases/
    |   `-- planner evaluation scenarios
    |
    |-- scripts/
    |   |-- run_mvp_evaluation.py
    |   `-- run_responsible_ai_evaluation.py
    |
    `-- tests/
        `-- study_planner/