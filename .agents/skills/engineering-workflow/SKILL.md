---
name: engineering-workflow
description: Investigate, implement, verify, and independently review changes in repos with an agentctl profile. Use for code and infrastructure tasks that require explicit acceptance criteria, reproducible verification, or resumable progress.
---

# Engineering workflow

1. Confirm the scope, acceptance criteria, and repository boundaries. Capture HEAD, branch and working tree status before editing. For defects, reproduce or document the evidence and where it stops. Delegate according to the repo's AGENTS.md when authorized.
2. Run `.agent/agentctl audit` for profile validation and risk hints. Identify additional relevant paths and the consequences of failure. For unavailable prerequisites, record which checks are blocked. Existing CI and repo guidance define their own coverage.
3. For work that may need to resume, choose a task ID and use `.agent/agentctl progress --task ID --goal "..." --expected "..."`. Reuse the ID in the verifier handoff and use `.agent/agentctl status --task ID` to read the recorded state. Store sanitized observations and concise notes. Keep credentials, private logs and sensitive output out of task state.
4. Keep one implementation owner. Confirm the regression fails on the original code when a practical reproduction exists. Verify independently with the repository's affected tests. Review the checkout and profile before `.agent/agentctl check quick --trusted --task ID`. Use the full or supplemental repo checks as needed. On failure, record `progress --task ID --expected "..." --actual "..." --dead-end "..." --next "..."`. Use a consistent sanitized observation when the same failure recurs. Escalate after an equivalent failure recurs or the repair budget is exhausted. Record new evidence in `resume --task ID --reason "..."` before resuming a paused task.
5. Review the stable source snapshot independently after affected verification passes. Rerun affected verification and then review for source changes. Report scope, commands and results, unavailable independent checks, and residual risks. Keep commits, pushes, deployment and external mutations within explicit authorization.
6. When a lesson is reusable, record it with `progress --task ID --lesson "..."` and propose the smallest durable repo change. Use a regression test for behavior, dependency setup for repeatable environment issues, and repo guidance for project-specific conventions.
