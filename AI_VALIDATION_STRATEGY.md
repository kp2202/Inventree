# AI Validation Strategy

A general framework for validating AI-generated tests, AI-generated code, and the AI
agents that produce them. The guiding principle: **AI output is a draft, not a verdict.**
It is confident and plausible-sounding regardless of whether it is correct, so every
category below relies on an independent, empirical check rather than trusting the AI's
own explanation of its work.

## 1. Validating AI-generated tests

| Risk | Validation technique |
|---|---|
| Test asserts the wrong "expected" behaviour (agent guessed instead of checking) | Cross-check every expected result against the real system (live API schema, rendered UI, documented spec) — never against the agent's memory of "typical" behaviour |
| Shallow or vague test cases | Require each case to have an explicit precondition → action → expected result; reject anything untestable as written |
| Duplicate/near-duplicate cases inflating coverage numbers | Manual dedup pass; group by feature/endpoint and look for gaps, not just volume |
| Missing negative/edge cases | Explicitly prompt for and review boundary, invalid-input, permission, and concurrency cases separately from happy-path cases |
| Tests that can never fail (false confidence) | Mutation check: deliberately break the feature or invert the assertion and confirm the test actually fails |
| Coverage that looks complete but isn't | Map test cases back to a requirements/spec checklist and confirm 1:1 traceability, not just a plausible-looking list |

## 2. Validating AI-generated code (including test automation)

| Risk | Validation technique |
|---|---|
| Code passes tests but doesn't reflect real system behaviour | Run against a real environment/instance (not mocks) wherever feasible; a green suite against a fake is worthless |
| Silent no-op bugs (e.g. cleanup/teardown that looks right but does nothing) | Verify side effects independently (e.g. check the database/API state after teardown, not just the absence of an exception) |
| Hardcoded secrets, credentials, or environment-specific values | Automated secret scanning + manual review before merge; move to env-var/config-driven values |
| Injection risks (SQL, command, XSS, unsafe eval/dynamic exec) | OWASP-aligned static review of any code that builds queries, shells out, or renders untrusted input |
| Brittle selectors/locators or timing-based flakiness | Prefer accessibility-based/semantic locators over structural ones (CSS nth-child, XPath); replace fixed sleeps with explicit wait conditions; re-run suites multiple times to surface flakiness |
| Plausible-but-wrong assumptions about a framework/library/API's behaviour | Verify against the actual live system/docs, not the agent's explanation — this is the single most common failure mode observed with AI-generated code |
| Test-order dependencies / non-idempotent data | Run tests in isolation and in shuffled order; ensure fixtures create uniquely-scoped data per run |
| Over-engineered or unnecessarily broad changes | Diff review against what was actually requested; reject scope creep even if the extra code "looks fine" |

General code review gates before accepting AI-authored code:
1. **Does it run, unmodified, against the real target system?**
2. **Does breaking the underlying feature make the test/code fail?** (mutation sanity check)
3. **Is there anything hardcoded that shouldn't be (secrets, URLs, IDs)?**
4. **Would a security review (OWASP Top 10 lens) flag anything?**
5. **Is the diff limited to what was asked, with no unrequested refactors?**

## 3. Validating AI agents (process-level)

Validating the *agent* is different from validating a single output — it's about whether
the agent can be trusted repeatedly, and where its blind spots are.

- **Keep a prompt-and-correction audit trail.** Record every prompt given to the agent
  alongside what it got wrong and how it was corrected. This turns invisible failure modes
  into a searchable history and reveals recurring mistake patterns over time.
- **Human-in-the-loop gating for irreversible actions.** Agents should never autonomously
  delete data, deploy, push code, or modify shared infrastructure — those actions require
  explicit human confirmation regardless of how confident the agent's plan sounds.
- **Incremental checkpoints over one large generation pass.** Break work into small,
  independently reviewable phases (e.g. requirements → test design → implementation →
  deployment) so mistakes are caught close to their source instead of compounding silently
  across a large output.
- **Reproducibility check.** Re-run the same or similar prompts and confirm the agent
  produces comparably correct output, not a one-off lucky result. An agent that is only
  right once isn't validated.
- **Known-limitation tracking.** Maintain a running list of the agent's recurring mistake
  categories (e.g. guessing an API path instead of checking the schema, assuming generic
  framework conventions that don't hold for this specific system, generating brittle UI
  selectors) and feed that back into future prompts to pre-empt them.
- **Independent fact-checking against the live system.** Whenever the agent states something
  as fact about how a system behaves, verify it directly (call the real API, inspect the
  real DOM, read the real docs) rather than accepting the explanation — the agent's
  confidence level carries no signal about correctness.

## Summary

- **Tests**: validate against the real spec/system, not the agent's assumptions; prove each
  test can actually fail.
- **Code**: run it for real, security-review it, and confirm side effects actually happen.
- **Agents**: validate the process — audit trail, human gating on irreversible actions,
  incremental review, reproducibility, and a living list of known blind spots.
