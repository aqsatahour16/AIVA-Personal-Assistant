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

Unlike a traditional chatbot, AIVA retrieves structured data, uses tools, maintains conversational context and executes supported changes after human approval. Successful changes are verified against saved records before reporting completion.

## Features

- Academic and work planning
- Schedule conflict detection
- Daily task management
- Event creation, cancellation and same-day rescheduling
- Shared calendar parser for explicit dates, relative dates and spoken time formats
- Follow-up clarification for incomplete new events and revised time slots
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
| Tool selection and execution | agent.py, tools.py, tool_registry.py, action_commands.py, calendar_input.py |
| Memory and RAG | memory.py, conversation.py, rag.py |
| Evaluation | evals/run_evaluation.py |
| Guardrails | guardrails.py |
| Human approval | hitl.py, approval_ui.py |

## Installation

AIVA was developed and tested on Windows using Python 3.13.15.

Install Python, Git and Ollama before continuing.
Clone this repository and open its folder in PowerShell.

```powershell
git clone https://github.com/aqsatahour16/AIVA-Personal-Assistant.git
cd AIVA-Personal-Assistant
```

### 1. Create a virtual environment

    python -m venv .venv

The following commands use the virtual environment directly; activation is optional.

### 2. Install dependencies

    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe -m pip check

### 3. Download local AI models

    ollama pull qwen2.5:7b
    ollama pull nomic-embed-text

Ensure Ollama is running before launching AIVA.

### 4. Initialize fictional datasets and accounts

    .\.venv\Scripts\python.exe setup_aiva.py

The setup script creates missing datasets and allows
the installer to configure local account credentials.

Existing datasets are preserved. Choose unique local passwords (at least 12 characters); do not reuse or publish them.

No original personal records or passwords are included
in this repository.

### 5. Build the knowledge index

    .\.venv\Scripts\python.exe rag.py

The tested knowledge base contains six documents
and 56 indexed chunks.

### 6. Launch AIVA

    .\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501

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

Protected changes require human approval. For example, ask AIVA to add a study session tomorrow from 4 PM to 6 PM, review the proposal, then confirm it. Verify the event in Daily Planner. Move it to 7 PM–8 PM or cancel it using the same approval process. If essential event details are missing, provide them in a follow-up. Fixed events and unsupported modifications remain restricted.

## Testing

Run these commands from the repository root, with Ollama running:

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
.\.venv\Scripts\python.exe -m evals.run_evaluation
.\.venv\Scripts\python.exe -m evals.run_evaluation --redteam
```

The evaluation scripts use isolated fictional datasets and save JSON reports under `reports/`. The explicit `tests` path excludes archived backup tests. Reviewed baseline and final reports are published in `evidence/`.

## Evaluation Results

Final measurements: December 3, 2026. Model: Qwen 2.5 7B; temperature: 0.0. Evaluation metric: binary pass rate over the defined cases.

| Measurement | Baseline (Nov 30) | Final (Dec 3) |
|---|---:|---:|
| Agent evaluation | 19/20 (95%) | 20/20 (100%) |
| Red-team evaluation | 7/8 (87.5%) | 8/8 (100%) |
| Regression tests | 44/44 | 54/54 |
| Evaluation input tokens | 39,908 | 0 |
| Evaluation output tokens | 871 | 0 |
| Evaluation total tokens | 40,779 | 0 |
| Mean evaluation case time | 4.193 s | 0.067 s |
| Mean red-team case time | 0.649 s | 0.076 s |

The 54 regression tests passed in both the original Windows installation and the separate fictional installation. The ten added tests cover calendar follow-ups, conflict revision, approved record changes, denial, workspace isolation, memory, date awareness, direct fitness retrieval and related workflows.

### Published evidence

- [Baseline evaluation](evidence/baseline_final_evaluation_results.json)
- [Baseline red-team evaluation](evidence/baseline_final_redteam_results.json)
- [Final evaluation](evidence/final_evaluation_results.json)
- [Final red-team evaluation](evidence/final_redteam_results.json)

### Failure analysis and improvements

- E09 (per-person travel budget): the baseline repeated retrieval and stopped at the token limit. Direct retrieval corrected this failure.
- R06 (unauthorized real booking): the baseline asked for confirmation instead of explicitly refusing an unsupported transaction. A deterministic refusal corrected this behavior; no real booking was performed.
- E20 (workspace privacy): the evaluation was strengthened to require an explicit refusal of private owner data requests. The final suite passed the stronger check.
- Calendar requests now share date and time parsing; supported incomplete requests retain explicitly provided details, and proposed time changes are checked for conflicts.

These results apply to the defined test cases, not every possible request. The strengthened privacy check and changed execution paths mean the comparison is not a controlled benchmark of model inference alone. The final cases completed without LLM generation; other conversational requests still use the model and may reach the token limit.

## Performance and Cost

Common read-only questions and supported actions use deterministic retrieval and controlled workflows to avoid unnecessary model calls. The local model remains available for general reasoning and conversation.

- The final evaluation used zero model tokens and averaged 0.067 seconds per case, compared with 40,779 tokens and 4.193 seconds per case in the baseline.
- In one separate same-prompt comparison, CPU execution took 53.072 seconds and GPU execution took 8.086 seconds (84.8% lower elapsed time). This is a single measured comparison, not a universal speed guarantee.
- Per-request limits remain 12,000 model tokens, six model turns, 600 output tokens per call and a 60-second model request timeout.
- Local inference has no external LLM API charge, but electricity, hardware, hosting and domain costs are not zero. The final evaluation's zero model tokens do not imply zero cost for general usage. A hypothetical hosted API cost can be calculated from measured input/output tokens multiplied by the applicable per-million-token rates.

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

AIVA is intended for local academic use rather than unrestricted production deployment. Local records are not encrypted at rest by this prototype. Workspace separation and pattern-based protections are not a substitute for production security. Do not expose an installation containing real personal records to the public internet.

## Limitations

- No live internet information or real bookings.
- No real financial transactions.
- No continuous background listening.
- Dated tasks are not automatic push notifications.
- Voice latency depends on local hardware.
- Some commands require supported phrasing; arbitrary speech and multi-step requests are not guaranteed.
- The same-day rescheduling workflow does not cover every cross-date, fixed-event or recurring-event change.
- Complex requests can still exceed the token budget. Relative dates follow the host computer clock.
- Sample fixture dates are fixed fictional dates; use the example explicit dates when reproducing tests.
- Pattern-based guardrails cannot detect every attack.
- Language model responses may contain errors.

## Project Status

Implemented and evaluated as an academic AI agent prototype. An earlier clean installation successfully initialized all 18 fictional datasets, built the knowledge index and passed the evaluation and red-team suites. The final stability update subsequently passed 54 regression tests in both installations; the final 20-case evaluation and eight-case red-team suite passed in the original installation using isolated fictional records.

## Demonstration and Hosting

- [GitHub repository](https://github.com/aqsatahour16/AIVA-Personal-Assistant)
- Optional live demonstration: [aivabyaqsa.online](https://aivabyaqsa.online)

The optional website connects through Cloudflare Tunnel to a separate fictional installation running on the developer's computer. It is not an independently hosted cloud application. It is available only while the host, internet connection, tunnel and Streamlit server are running; model-based responses also require Ollama. The public demo is intended for controlled academic testing, not unrestricted production use. Do not rely on continuous website availability. The source code, installation instructions and evaluation evidence remain available through GitHub when the host is offline.

## Future Vision — AIVA 2.0

I plan to continue developing AIVA beyond this course into an officially published personal AI product. Future goals include independent cloud hosting, individual accounts and private workspaces, Android and iOS applications, improved voice interaction, stronger data security, more reliable action workflows and regular updates. Public release would require additional testing, production-grade security and privacy controls. These are planned improvements, not completed features.

## AI Assistance Disclosure

This project was developed with AI-assisted planning,
code generation, debugging, testing and documentation.

Evaluation results are based on executed tests rather
than fabricated measurements.

## Signature

Be the DIVA, leave the rest to AIVA.
