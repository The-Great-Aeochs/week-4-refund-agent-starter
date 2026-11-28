---
name: stage-2-reliability
description: Build and verify one refund-agent reliability fix after the learner agrees to its behavior.
---

Ask which feature to build. Review the actual Stage 1 work and keep the original failing profile available.

- **Retry the policy lookup.** Ask which errors should be retried, how many attempts to allow, and what happens when they are exhausted. In the reference run, only a timeout on the read-only policy call is retried. A transient timeout succeeds on attempt two. A persistent timeout stops after two attempts and returns manual review.
- **Validate eligibility.** Ask which tool data is authoritative, whether the cutoff is inclusive, and what to return when policy data is missing. The reference uses the returned order age and policy window, approves through day 30, and defers if no policy was retrieved.

Verify both the failing case and its matching control using [the scenario table](../../docs/VERIFICATION.md). Use the trace to show what changed.
