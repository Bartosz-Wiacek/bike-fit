# AGENTS.md

Use the docs folder as the source of truth.

Do not add features outside the MVP scope.

Repository structure:
frontend contains the Next.js app.
backend contains the FastAPI app.
docs contains project documentation and product rules.

Use pnpm for frontend.
Use Python 3.11+ and FastAPI for backend.

Follow these documents first:
docs/04-mvp-scope-and-user-flow.md
docs/05-api-contract.md
docs/06-data-model.md
docs/07-pose-analysis-spec.md
docs/09-ai-coding-instructions.md
docs/10-testing-and-validation.md

Core constraints:
Do not use paid APIs.
Do not train custom ML models.
Use MediaPipe for pose estimation.
Keep recommendations rule-based.
Keep manual frame selection in MVP.
Do not add auth, payments, analytics, or marketing pages.
Do not replace the documented API contract unless explicitly asked.

Before coding:
Read relevant docs.
Summarize the intended change.
List files you plan to edit.
Keep changes small.

Done means:
The app runs locally.
The changed part follows the docs.
Relevant tests or smoke checks pass.
No undocumented features are added.