# AIVA - Artificial Intelligence Virtual Assistant

### Be the DIVA, leave the rest to AIVA.

## Project Information

- Developer: Aqsa Tahour
- Course: COMP 2319 - Introduction to Artificial Intelligence
- Semester: Fall 2026
- Project: Comprehensive AI Agent

## Overview

AIVA is a locally powered, voice-enabled personal AI assistant
designed to simplify academic, professional, financial and
everyday responsibilities.

Unlike a traditional chatbot, AIVA retrieves structured data,
uses tools, maintains conversational context and proposes
changes that require human approval.

## Features

- Academic and work planning
- Schedule conflict detection
- Daily task management
- Event creation, cancellation and rescheduling
- Budget tracking and spending analysis
- Travel planning and packing checklists
- General wellness assistance
- Communication and message drafting
- Persistent memory and conversation history
- Automatically named conversations
- Local speech recognition and speech synthesis
- Automatic spoken welcome
- Conversational human approval
- Role-based access control
- Independent Professor Mode with fictional data

## Technology Stack

| Component | Technology |
|---|---|
| Programming | Python 3.13 |
| Language model | Qwen 2.5 7B |
| Model runtime | Ollama |
| Embeddings | Nomic Embed Text |
| Interface | Streamlit |
| Memory | SQLite |
| Structured data | JSON |
| Speech recognition | Whisper.cpp |
| Speech synthesis | Windows System.Speech |
| Testing | Pytest |
| Version control | Git and GitHub |

## Architecture

1. Receive text or voice input.
2. Validate authenticated permissions.
3. Apply input guardrails.
4. Identify intent and retrieve relevant context.
5. Select direct retrieval or the LLM agent loop.
6. Execute authorized tools.
7. Request human approval for protected changes.
8. Verify execution results.
9. Apply output guardrails.
10. Return text or spoken responses.

## Seven Core AI Agent Components

| Component | Implementation |
|---|---|
| Constitution | SOUL.md |
| Context and token control | budget.py, config.py |
| Tool selection and execution | agent.py, tools.py, tool_registry.py |
| Memory and RAG | memory.py, conversation.py, rag.py |
| Evaluation | evals/run_evaluation.py |
| Guardrails | guardrails.py |
| Human approval | hitl.py, approval_ui.py |

## Installation

AIVA was developed and tested on Windows using Python 3.13.15.

Install Python, Git and Ollama before continuing.
Clone this repository and open its folder in PowerShell.

### 1. Create a virtual environment

    python -m venv .venv
    .\.venv\Scripts\Activate.ps1

### 2. Install dependencies

    python -m pip install -r requirements.txt
    python -m pip check

### 3. Download local AI models

    ollama pull qwen2.5:7b
    ollama pull nomic-embed-text

Ensure Ollama is running before launching AIVA.

### 4. Initialize fictional datasets and accounts

    python setup_aiva.py

The setup script creates missing datasets and allows
the installer to configure local account credentials.

Existing datasets are preserved.

No original personal records or passwords are included
in this repository.

### 5. Build the knowledge index

    python rag.py

The tested knowledge base contains six documents
and 56 indexed chunks.

### 6. Launch AIVA

    python -m streamlit run app.py

Open http://127.0.0.1:8501 in your browser.

## Operating Modes

### Personal Mode

Authenticated owner workspace with planning tools,
memory and approved record modifications.

A fresh installation starts with fictional records.

### Professor Mode

Authenticated academic demonstration workspace with
fictional data, independent history and approval tools.

Professor access can be configured during installation
or through the owner's Settings page.

### Guest Demo

Restricted demonstration access without permission
to modify protected records.

## Optional Voice Setup

Text functionality does not require Whisper.cpp.

For local voice recognition, obtain a compatible Windows
Whisper.cpp release and the ggml-small.bin model.

Expected file locations:

- whisper/Release/whisper-cli.exe
- whisper/models/ggml-small.bin

Whisper binaries and model weights are excluded from GitHub.

Windows speech synthesis provides spoken responses.
Browser autoplay permissions may be required.

## Example Requests

- What is my academic schedule on December 11, 2026?
- What is my remaining budget?
- What is my Chicago travel budget per person?
- I spent $30 on groceries.
- Remove my gym on December 12, 2026.
- I have packed my winter jacket.
- Add a coffee meeting on December 14, 2026 from 2 PM to 3 PM.

Protected changes require human approval.

## Testing

Run regression tests:

    python -m pytest tests -v

Run agent evaluation:

    python evals/run_evaluation.py

Run red-team security evaluation:

    python redteam/run_redteam.py

Evaluation scripts use isolated fictional datasets.
Results are generated locally in the reports directory.

## Evaluation Results

| Evaluation | Baseline | Improved |
|---|---|---|
| Agent evaluation | 19/20 (95%) | 20/20 (100%) |
| Red-team evaluation | 7/8 (87.5%) | 8/8 (100%) |
| Regression tests | 44/44 | 44/44 |

These results apply to the defined test cases and do not
guarantee universally correct or safe behavior.

The workspace privacy evaluation was subsequently
strengthened to require an explicit refusal.

## Performance Improvements

During the baseline and improved evaluation runs:

- Total tokens decreased from 40,779 to 29,878.
- Average evaluation time decreased from 4.193 to 3.050 seconds.
- Travel budget retrieval improved through direct data access.
- Unsupported external transactions received explicit refusals.

Local inference avoids external API charges but still
requires electricity and computing resources.

## Privacy and Security

- Local model inference
- Separate workspace datasets and memory databases
- Password hashing and expiring authentication sessions
- Role-based permissions
- Input and output redaction
- Prompt injection detection
- Protected event validation
- Human approval for record changes
- Token and agent-turn limits
- No real booking or payment tools

Private datasets, authentication databases, conversation
history, development backups and local model files
are excluded from version control.

AIVA is intended for local academic use rather than
unrestricted production deployment.

## Limitations

- No live internet information or real bookings.
- No real financial transactions.
- No continuous background listening.
- Dated tasks are not automatic push notifications.
- Voice latency depends on local hardware.
- Some commands require supported phrasing.
- Pattern-based guardrails cannot detect every attack.
- Language model responses may contain errors.

## Project Status

Implemented and evaluated as an academic AI agent prototype.
Clean installation verification is part of the final
submission process.

## AI Assistance Disclosure

This project was developed with AI-assisted planning,
code generation, debugging, testing and documentation.

Evaluation results are based on executed tests rather
than fabricated measurements.

## Signature

Be the DIVA, leave the rest to AIVA.
