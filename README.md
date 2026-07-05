# AI GenAI Computer Use

Claude Computer Use API integration for autonomous desktop automation with security hardening, prompt injection defense, and action whitelisting.

## Key Learning Objectives

- Understand how large language models interpret screenshots to perceive and reason about graphical user interfaces
- Implement an autonomous screenshot-to-action loop that drives desktop applications without human intervention
- Apply visual grounding techniques that map model outputs to precise screen coordinates for clicking, typing, and scrolling
- Build security layers including action whitelisting, domain filtering, and command blocklists to constrain AI-driven automation
- Detect and defend against prompt injection attacks embedded in screenshots or on-screen text
- Design a pipeline orchestrator that manages multi-step tasks with retry logic, timeouts, and session state
- Integrate the Anthropic Claude Computer Use API with proper tool definitions, message formatting, and response parsing
- Develop validation schemas using Pydantic to enforce type-safe action models and task configurations
- Containerize an AI automation service with Docker and expose it through a FastAPI REST interface
- Write integration and unit tests for non-deterministic AI workflows using mocking and assertion strategies

## Table of Contents

1. [Overview](#overview)
2. [Project Structure](#project-structure)
3. [Deployment](#deployment)
4. [API Reference](#api-reference)
5. [Testing](#testing)

---

## End-to-End Flow

```mermaid
graph TD
    A[Automation Task] --> B[Pipeline Orchestrator]
    B --> C[Capture Screenshot]
    C --> D[Send to Claude Computer Use API]
    D --> E[Claude Analyzes Screen]
    E --> F[Returns Action + Reasoning]
    
    F --> G{Injection Detection}
    G -->|Suspicious| H[Abort Session]
    G -->|Safe| I{Action Validation}
    
    I -->|Blocked| J[Skip Action / Log]
    I -->|Allowed| K[Execute Action]
    
    K --> L{Task Complete?}
    L -->|No| C
    L -->|Yes| M[Return Session Result]
    
    subgraph Security Layer
        G
        I
        N[Domain Whitelist]
        O[Command Blocklist]
        P[Bounds Checking]
    end
```

---

## Overview

| Component | Description |
|-----------|-------------|
| Computer Use Client | Claude API wrapper for screenshot→action interactions |
| Automation Pipeline | Orchestrates the capture→analyze→act loop |
| Security Validator | Action whitelisting, domain filtering, command blocking |
| Injection Detector | Detects prompt injection in screenshots and reasoning |

---

## Project Structure

```
ai-genai-computer-use/
├── src/computer_use/
│   ├── api/router.py              # REST API endpoints
│   ├── client/anthropic_client.py # Claude Computer Use API client
│   ├── config/settings.py         # Configuration
│   ├── models/schemas.py          # Action, Session, Task models
│   ├── pipeline/orchestrator.py   # Main automation loop
│   ├── security/validator.py      # Action validation + injection detection
│   └── main.py                    # FastAPI entry point
├── tests/
├── config/
├── pyproject.toml
├── Dockerfile
└── docker-compose.yml
```

---

## Deployment

```bash
poetry install
cp .env.example .env
poetry run python -m uvicorn computer_use.main:app --reload --port 8000
poetry run pytest
docker-compose up --build
```

---

## API Reference

### POST /api/v1/computer-use/execute
Execute an automation task.
```json
{
  "task_id": "form-fill-1",
  "description": "Fill out the login form with test credentials",
  "url": "http://localhost:3000/login",
  "max_steps": 20,
  "timeout_seconds": 120
}
```

### GET /api/v1/computer-use/health
Health check.

---

## Testing

```bash
poetry run pytest --cov=src/computer_use --cov-report=term-missing
```
