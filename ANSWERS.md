# Educ'k | Educator AI assessment answers

The working CLI uses fictional data. The architecture and rollout plan describe how I would evaluate and extend the existing platform after receiving access.

## 1. GitHub and source code

- Confirm company ownership and get authorized access to the outgoing team's repositories. If an original repository is unavailable, recover the best available company-authorized clone or backup and compare its commit with the deployed version. Record any missing source.
- Prefer a supported transfer into a company-owned GitHub organization; otherwise mirror authorized Git history, branches, and tags into a new company repository. Check Git LFS and submodules separately. Inventory/migrate issues, releases, wiki, CI configuration, webhooks, rules, permissions, and secrets separately where needed; Git history alone is not the whole project. [1]
- Check completeness against the deployed application: dependency lockfiles, assets, database schemas/migrations, infrastructure configuration, workflow exports, prompt versions, approved-resource manifest, and license requirements. Match build/deployment versions and record gaps and acceptance criteria.
- Create an access register covering GitHub, hosting/SSH, DNS/TLS, databases/backups, n8n, GoHighLevel, Airtable, Pinecone, Drive/OAuth, AI providers, billing, and monitoring. Record owner, environment, scope, renewal/recovery process, and secret location - never secret values in the documentation.
- Have the company own billing and administrator/recovery accounts, use MFA and least-privilege service accounts, and store credentials in an approved secrets manager. Rotate transferred credentials and retire outgoing access through a coordinated handover that avoids locking the company out.
- Review unfamiliar scripts and scan code/history/dependencies before running them; then build from a clean clone in an isolated staging environment with fictional data. Run automated tests and smoke-test core journeys, integrations, migrations, failure paths, and deployment/rollback; do not test against production student data.
- Document setup, environment-variable names, architecture/data flows, API/webhook dependencies, deployment, restoration, monitoring, and incident response. Prove that a company-controlled account can deploy and restore without the outgoing team's personal accounts.
- Agree on a handover checklist with an owner for each missing item, a risk-ranked backlog, and explicit acceptance of remaining limitations. Keep the previous release recoverable until the new deployment is verified.

## 2. AI integration prototype

The quick demo follows one fractions request through three decisions. A teacher gets an activity and learning check, a principal gets a grade-level pilot, and a superintendent reviews resources before deciding whether to expand. Practice mode uses keyword-matched samples. The CLI also includes bounded retries, readable errors, metadata logging, and a `--json` option for scripts. [Run the demo](README.md#try-the-prototype).

Practice mode reuses exact repeat answers within the same session and role. A cache hit records zero provider attempts and a fresh request ID. Users can reopen earlier results from session history, which keeps requests and answers in memory until they quit.

The optional adapters use OpenAI's Responses API and Anthropic's Messages API. Their request and response contracts were tested with offline fixtures. A live integration test would require an explicit `--live` flag, environment-based credentials, and an approved model ID. The CLI uses the selected role to choose the answer style. Production would derive the user's allowed role and district from a verified account. [3]

## 3. Automation and integration

![Proposed request and knowledge flow](docs/diagram.png)

**Provider switching (3 sentences):** Put provider-specific requests and response parsing behind one interface, `generate(role, request) -> AIResult`, with common error and usage fields. Select an approved provider/model through configuration so n8n, prompt lookup, retrieval, and the user interface remain unchanged. Before switching, validate prompt behavior, token limits, quality, price, and the district's vendor/data-processing permissions; do not silently fail over sensitive data to an unapproved provider.

**Implementation notes:** Resolve district and authorized role server-side. Match an approved, versioned Airtable prompt by district/role/intent; only retrieve approved Drive resources for that district and role, with Pinecone optional when search volume justifies it. Preserve source IDs, versions, ACLs, and approval state at ingestion and retrieval, recheck eligibility before use, and remove stale/revoked material from indexes and caches. Treat retrieved documents as untrusted content, not instructions. Missing approved evidence should produce an explicit limitation or human-review route, not invented district policy. [8]

**Logs:** Emit request ID, opaque tenant ID in production, provider/model, prompt version, status/error category, attempts, duration, and token/cost metadata. Do not log names, raw requests, generated answers, retrieved documents, API keys, or raw exception bodies. Review every logging layer: n8n execution histories, failed/manual runs, ingress/proxy logs, and provider settings; restrict access and configure deletion/pruning. The CLI logs only local request metadata; it does not implement production retention, tenant authentication, or cost reconciliation. [4][7]

## 4. Troubleshooting

| Problem | First check | Likely fix, based on evidence | Preventive measure/tool |
| --- | --- | --- | --- |
| AI responses fail intermittently | Trace a failed request ID and group failures by error type, provider/model, and latency. | For throttling or temporary server errors, use capped backoff with jitter and honor `Retry-After`. Correct invalid credentials or request configuration before trying again. After a timeout, account for the possibility that the provider completed the request. | Alert on error rates by category so operators can distinguish throttling from configuration failures. |
| Automations create duplicate records | Trace one source event across workflow runs. Check for repeat delivery, concurrent runs, or a retry after the destination already accepted the write. | Atomically claim a durable key combining district, source, and event ID. Record the destination ID and verify the destination after uncertain writes before replaying. | Add a test that replays the same event concurrently and verifies that only one record is created. |
| API costs suddenly increase | Compare provider billing with request volume, model changes, tokens per request, and retries by workflow. | Pause the runaway workflow or revoke a compromised key. Fix the cause, such as a retry loop or excessive prompt context, and confirm spend returns to baseline. | Enforce a per-workflow usage budget with a stop threshold. |

## 5. Data security and compliance

- **Protect student and employee information.** Require verified identity, role-based permissions checked server-side, and MFA for privileged accounts. Encrypt records and backups, audit access, and set retention and deletion rules.
- **Minimize provider disclosure.** Send only approved fields and excerpts needed for the request. Prefer aggregate or properly de-identified data. Have the district review vendor handling of training, retention, and subprocessors before sending real records. [4]
- **Separate districts.** Derive the district from the signed-in account and enforce it when reading or writing databases, files, indexes, caches, and exports. Test that an account from one district cannot access another district's records. [8]
- **Respond to an exposed credential.** Revoke it immediately, deploy a replacement from the secrets manager, and review activity and billing for misuse. Coordinate repository history cleanup if needed, then enable secret scanning and push protection where available. [2]
- **Support FERPA.** Ask district privacy and legal staff to confirm the permitted purpose and the basis for sharing. If using the school-official exception, review vendor direct control, legitimate educational interest, and reuse and redisclosure restrictions. [5]
- **Review HIPAA applicability separately.** Have counsel determine which records and organizations are covered. Where applicable, confirm eligible services, business associate agreements, safeguards, and breach duties before processing protected health information. [6]

## 6. 30-day plan

At 10–15 hours per week, I would focus the first month on assessment, the highest-risk fixes, and preparing one workflow for a pilot. I would send a weekly summary of completed work, blockers, and decisions needed.

| Week | Priority 1 | Priority 2 | Priority 3 |
| --- | --- | --- | --- |
| 1 – Take stock | Inventory source, hosting, access, and dependencies and confirm company ownership. | Reproduce a core workflow in staging with fictional data. | Rank gaps by launch impact and estimated effort, with a named owner for each critical risk. |
| 2 – Fix the biggest risk | Address the highest-priority confirmed security or reliability problem. | Reproduce the failure, add a regression test, and verify the fix in staging. | Document setup, recovery, and the steps to roll back the change. |
| 3 – Improve one workflow | Work on the highest-impact unfinished step in one educator workflow, with explicit acceptance criteria. | Measure calls and tokens per request, then reduce one confirmed source of avoidable cost. | Test the workflow with fictional requests and update the operator notes. |
| 4 – Review pilot readiness | Review quality, access, vendor approvals, and rollback readiness against agreed criteria. | Start a small pilot if the criteria are met. Otherwise, hand over a dated plan to resolve the blockers. | Confirm the maintenance owner, monitoring cadence, and next priorities for development and launch. |

**AI development tools (2 sentences):** I would use approved AI tools to help draft code, tests, and documentation using synthetic inputs and only code/context the company authorizes me to share, never credentials or production student/employee records. I would review and understand every change, verify behavior against official documentation, and require tests, security checks, and human review before deployment.

## References

Official references for the proposed design and API contracts.

1. GitHub, [Transferring a repository](https://docs.github.com/en/repositories/creating-and-managing-repositories/transferring-a-repository).
2. GitHub, [Removing sensitive data from a repository](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository).
3. OpenAI, [Create a model response](https://developers.openai.com/api/reference/resources/responses/methods/create). Anthropic, [Create a Message](https://platform.claude.com/docs/en/api/messages/create) and [API versions](https://platform.claude.com/docs/en/api/versioning).
4. OpenAI, [Data controls in the OpenAI platform](https://developers.openai.com/api/docs/guides/your-data).
5. U.S. Department of Education, [Who is a school official under FERPA?](https://studentprivacy.ed.gov/faq/who-school-official-under-ferpa).
6. HHS, [FERPA or HIPAA for school student health records](https://www.hhs.gov/hipaa/for-professionals/faq/does-hipaa-apply-to-school-student-health-records/index.html); [Guidance on HIPAA and Cloud Computing](https://www.hhs.gov/hipaa/for-professionals/special-topics/health-information-technology/cloud-computing/index.html).
7. n8n, [Manage execution data](https://docs.n8n.io/deploy/host-n8n/configure-n8n/scaling/manage-execution-data.md); [Execution environment variables](https://github.com/n8n-io/n8n-docs/blob/main/docs/deploy/host-n8n/configure-n8n/basic-configuration/use-environment-variables/executions.md).
8. Pinecone, [Working with namespaces](https://sdk.pinecone.io/python/how-to/vectors/namespaces.html).
