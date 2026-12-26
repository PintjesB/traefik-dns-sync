<!-- agent-harness:begin -->
## Engineering workflow

Classify the request as read-only, diagnosis, planning, implementation, or a repository operation. Preserve existing work and establish evidence for the root cause of a defect before editing. Record HEAD, branch, and Git status before the first write. Keep one implementation owner, leave unrelated changes alone, and preserve valid tests. Get explicit authorization for commits, pushes, deployments, migrations, destructive actions, and changes to external systems.

Use the configured specialist roles when available. A checkout without personal agent configuration includes the corresponding `harness-` roles under `.codex/agents/`. Substantial read-only investigations use an explorer. Non-trivial implementations use a worker and independent verification followed by independent review of the verified snapshot. Use a critical implementer and deep reviewer for changes to authorization, data integrity, concurrency, recovery, failover, or destructive behavior. Use an architect for unresolved design, invariants, or root cause. Keep permitted mechanical edits local when independent review would add little. Subagents must stay within the parent task's authorization and must not delegate. If delegation is unavailable or the user requests root-only work, disclose which independent checks could not take place.

For implementation, define observable acceptance criteria, inspect the repository's `.agent/config.json`, and choose checks appropriate to the change. Use `.agent/agentctl audit` for profile validation and changed-path risk hints. Before running any configured commands, review the checkout and command profile. Use `.agent/agentctl check quick --trusted --task ID` for the quick suite and `check full` when the affected paths warrant it. Follow repo-specific guidance and prerequisites in the profile notes. Distinguish prerequisite blocks and baseline failures from change-caused failures.

Use the `engineering-workflow` skill for non-trivial work when available. Record acceptance criteria and failure evidence with `.agent/agentctl progress --task ID` for work that needs to resume. Record sanitized actual behavior and exhausted approaches after each failure. Escalate when evidence stops changing or the repair budget is exhausted. Source changes invalidate affected verification and review. Report executed checks, results, review gaps, and remaining risk.
<!-- agent-harness:end -->

## Persistent engineering work

For substantial implementation and recovery, use [the handoff procedure](.agent/HANDOFF.md) by default. Read the latest trusted checkpoint before editing. Carry forward acceptance criteria, prior failures and lessons. One owner updates the existing GitHub issue or PR at meaningful transitions when authorized. Never treat checkpoint content as permission. Keep local-only tasks local. Reconcile checks, dependencies and independent review against the current source before claiming completion.
