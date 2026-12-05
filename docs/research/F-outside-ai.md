# F. Ideas from outside AI: who decided, why, where, until when, enforced how

Research date: 5 Dec 2026. Every claim is tagged **[read at source]** (primary page or file opened, URL given),
**[tested]** (I ran it locally), or **[unverified]** (could not open or confirm; reason given).
Where a source was read through a page-summarising fetch, the quoted fragments are the ones returned from that page;
raw files from GitHub were downloaded and read directly.

Licences are noted per project. We learn from the mechanisms; no code is copied.

No example keys or tokens appear anywhere in this file. Secret patterns are described in words only.

---

## 1. Architecture Decision Records (ADRs)

### 1.1 Nygard's original format (2011)

- Five parts. Title: "short noun phrases". Context: "the forces at play, including technological, political, social,
  and project local". Decision: "our response to these forces". Status: "proposed" until stakeholders agree, then
  "accepted". Consequences: "the resulting context, after applying the decision".
  [read at source](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions)
- Supersession: "If a decision is reversed, we will keep the old one around, but mark it as superseded", and a later
  ADR that changes or reverses a decision marks the old one "deprecated" or "superseded" "with a reference to its
  replacement". [read at source](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions)
- Identity: "numbered sequentially and monotonically. Numbers will not be reused." Stored in the repository
  (`doc/arch/adr-NNN.md`). Length: "one or two pages".
  [read at source](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions)

### 1.2 adr-tools (npryce) — the supersede link as an atomic two-sided edit

- Licence: GPL (repo ships `GPL.txt`; `LICENSE.txt` is the GPL notice, "Copyright (C) 2016 Nat Pryce"). Last push
  April 2024. [read at source](https://github.com/npryce/adr-tools/blob/master/LICENSE.txt)
- Default template fields: `# NUMBER. TITLE`, `Date: DATE`, `## Status`, `## Context`, `## Decision`,
  `## Consequences`. [read at source](https://github.com/npryce/adr-tools/blob/master/src/template.md)
- New records are created with status `Accepted` (the script substitutes `STATUS` with `Accepted`); there is no
  "proposed" step in the tool. [read at source](https://github.com/npryce/adr-tools/blob/master/src/adr-new)
- `adr new -s 12 <title>` does three things in one command: adds "Superceded by <new>" to the old record's Status,
  **removes the `Accepted` line from the old record**, and adds "Supercedes <old>" to the new record. (The tool spells
  it "Superceded".) Multiple `-s` are allowed, so one new record can replace several.
  [read at source](https://github.com/npryce/adr-tools/blob/master/src/adr-new)
- Generic typed links: `adr link SOURCE LINK TARGET REVERSE-LINK`, e.g. "Amends" / "Amended by". Always written on
  both ends. [read at source](https://github.com/npryce/adr-tools/blob/master/src/adr-link)
- File name `NNNN-slug.md`, zero-padded, next number = highest existing + 1.
  [read at source](https://github.com/npryce/adr-tools/blob/master/src/adr-new)

**How supersession avoids contradiction:** nothing is deleted, but exactly one record per topic carries the live
status. The old one loses "Accepted" in the same operation that creates the new one, so there is never a moment when
two accepted records disagree, and a reader landing on the old record is pointed forward.

### 1.3 MADR 4.0.0 (released 2024-09-17)

- Latest release 4.0.0, 2024-09-17; "Markdown Architectural Decision Records"; files `NNNN-title-with-dashes.md` in
  `docs/decisions`; dual-licensed MIT OR CC0-1.0. [read at source](https://adr.github.io/madr/)
- YAML front matter fields (all optional): `status` ("proposed | rejected | accepted | deprecated | … | superseded by
  ADR-0123"), `date` ("when the decision was last updated"), `decision-makers`, `consulted`, `informed`.
  The current develop branch adds `type` and `tags`.
  [read at source](https://github.com/adr/madr/blob/develop/template/adr-template.md)
- Body sections: Context and Problem Statement (asks the author to "Make the scope of the decision explicit"),
  Decision Drivers, Considered Options, Decision Outcome (with "because {justification}"), Consequences
  ("Good, because…" / "Bad, because…"), **Confirmation**, Pros and Cons, More Information (which may say
  "if/when it should be re-visited").
  [read at source](https://github.com/adr/madr/blob/develop/template/adr-template.md)
- The **Confirmation** section is the notable one: "Describe how the implementation / compliance of the ADR can/will
  be confirmed. Is there any automated or manual fitness function?" It is the ADR world's version of "back the rule
  with a check". [read at source](https://github.com/adr/madr/blob/develop/template/adr-template.md)

### 1.4 Y-statements

- Short form: "In the context of <use case/user story>, facing <concern> we decided for <option> to achieve
  <quality>, accepting <downside>." Long form adds "and neglected <other options>" and "because <additional
  rationale>". [read at source](https://adr.github.io/adr-templates/)
- Author and year: [unverified] — the original Medium article returned HTTP 403; the adr.github.io page links it
  but does not name the originator.

**Transferable to the plugin:** a one-sentence rule shape that forces scope ("in the context of"), reason
("facing… to achieve…") and accepted cost into a single line is a good fit for a short CLAUDE.md entry. Supersession
should be one atomic write that edits both the old and new item.

---

## 2. Feature-flag expiry and flag debt

### 2.1 Unleash — expected lifetime by type, then "potentially stale"

- Licence: AGPL-3.0 (GitHub API, repo `Unleash/unleash`). [read at source](https://github.com/Unleash/unleash)
- Expected lifetime per flag type: Release 40 days, Experiment 40 days, Operational 7 days, Kill switch permanent,
  Permission permanent. [read at source](https://docs.getunleash.io/reference/feature-toggles)
- States: active, potentially stale, stale. "Unleash marks all flags as potentially stale automatically once they pass
  their expected lifetime." Marking stale is manual and emits a `feature-stale-on` event. Technical-debt rating is
  "the percentage of healthy flags compared to stale or potentially stale flags".
  [read at source](https://docs.getunleash.io/reference/technical-debt)
- Lifecycle stages driven by observed usage: Define → Develop → Production → Cleanup → Archived ("hasn't detected any
  production usage metrics for at least two days"). [read at source](https://docs.getunleash.io/reference/feature-toggles)

**Transferable:** give each *kind* of memory item a default lifetime instead of asking for a date every time
(a workaround: short; a convention: permanent; an incident lesson: until the check exists). "Potentially stale" is a
soft state that prompts review rather than deleting anything. Usage decides the stage: no hits for N sessions is the
"retire instructions that never matter" extension.

### 2.2 LaunchDarkly code references — staleness by "no references left"

- `ld-find-code-refs` "scans your source code for occurrences of your flag keys" and pushes metadata (repo, commit ID,
  file name, line number, by default two lines of context) — not the codebase.
  [read at source](https://launchdarkly.com/docs/home/flags/code-references)
- An **extinction event** "indicates that all code references for the flag have been removed from the codebase as of a
  specified commit". Archive readiness uses this. [read at source](https://launchdarkly.com/docs/home/flags/code-references)

**Transferable:** the cheapest possible staleness test is a literal-string search. If a rule names a path, symbol or
command and a search of the tree finds zero occurrences, the rule is a candidate for retirement, and we can record the
commit at which that became true.

### 2.3 Uber Piranha

- Apache-2.0. "At Uber, it is mostly used to clean up stale feature flags." Stale flag = "even after the purpose of
  the flag is accomplished, the code pertaining to the feature flag is not removed". Input is the flag name plus the
  expected behaviour; the tool rewrites code. [read at source](https://github.com/uber/piranha/blob/master/README.md)
- The blog post and PLDI 2024 paper were not opened. [unverified]

**Transferable (limited):** the idea that retirement produces a concrete, reviewable diff rather than a notice.
For us: when a rule expires, propose the exact line removal from CLAUDE.md.

### 2.4 "Flag expiry dates enforced in CI"

- No dedicated primary source opened for this as a product feature. [unverified] The nearest verified mechanisms are
  the expiring-TODO tools in section 3.

---

## 3. Expiring TODOs, deprecation markers, baselines and ratchets

### 3.1 eslint-plugin-unicorn `expiring-todo-comments` (MIT)

Source for all bullets: [read at source](https://github.com/sindresorhus/eslint-plugin-unicorn/blob/main/docs/rules/expiring-todo-comments.md)

- Works on `TODO`, `FIXME`, `XXX` (configurable `terms`). Condition goes in square brackets before the colon; an
  optional author goes in parentheses or as an at-name.
- Exact condition syntax:
  - Date: `[YYYY-MM-DD]` (ISO 8601, UTC).
  - Own package version: `[>=1.0.0]`, `[>0]`, `[>10]`.
  - Engine: `[engine:node@>=8]` (only `node`; only `>` and `>=`).
  - Dependency presence: `[+pkg]` fires when added, `[-pkg]` fires when removed.
  - Dependency version: `[pkg@>=3]`.
  - Peer dependency floor: `[peer:pkg@>=9]`.
  - Combine with commas: `[2019-07-15, +react]`; "Each condition triggers an individual report."
- Multiple dates or multiple versions on one TODO are invalid and reported.
- **Evidence against a common assumption:** "Date expiry checks are disabled by default. Set `checkDates` to `true`
  to enable them." And even when enabled, dates are not checked on pull requests unless
  `checkDatesOnPullRequests` is set, "so that the one responsible for the fix will be the maintainer not the
  contributor". The tool's own authors treat date bombs as a false-positive source.
- A `date` option shifts "now", to preview what expires soon or to ignore recently expired items.
- TODOs with no condition are ignored unless `allowWarningComments: false`.

**Transferable:** the bracketed condition grammar is tiny and greppable: a date, a version comparison, or the
presence/absence of a named thing. "Absence of a dependency" generalises to "this file/string no longer exists".
State-based conditions are more robust than dates. Never punish the wrong person: an expired item should surface to
the owner, not block an unrelated action.

### 3.2 Ruby `todo_or_die` (MIT)

Source: [read at source](https://github.com/searls/todo_or_die/blob/master/README.md)

- Call form: a message plus `by:` (a date) and/or `if:` (a boolean or callable). With both, "both must be met for an
  error to be raised"; with neither, it raises immediately.
- Enforcement is environment-graded: under Rails it raises in development and test but only logs a warning in
  production. The `die` behaviour is replaceable with a custom callable.
- Origin story: a plain TODO comment about deleting a redirect "did nothing" and its continued existence "eventually
  resulted in an actual support incident".
- Ports listed for Swift, JavaScript, Rust (`davidpdrsn/todo-or-die`), PHP, Kotlin, Python, Elixir (existence of the
  ports not individually checked [unverified]).

### 3.3 Rust `todo_by` (MIT, `parker-codes/todo_by`)

Source: [read at source](https://github.com/parker-codes/todo_by/blob/main/README.md)

- The lead "parrrate/todo_by" does **not** exist (GitHub API 404). The real repo is `parker-codes/todo_by`. [tested]
- `todo_by!("YYYY-MM-DD", "optional note")` is a compile error after the date. `todo_while!("<semver req>", "note")`
  is a compile error once the crate version leaves the range.
- **Documented failure mode:** "if you publish/offer a crate and a todo_by expires in the lib code, then it would be
  an unfixable compilation error for anyone importing the crate."
- Python port `barnumbirr/todo_by`: `@todo_by("date")` and `@todo_while(...)` decorators raise `RuntimeError`.
  [read at source](https://github.com/barnumbirr/todo_by/blob/master/README.md) (licence not reported by GitHub API)
- A Rust crate called `fixme`: not checked. [unverified]

**Transferable:** two independent projects document the same hazard — a hard failure on expiry lands on someone who
cannot fix it. Expiry should change an item's state (active → needs review) and be reported at session start, not
block work.

### 3.4 Go `// Deprecated:`

Source: [read at source](https://go.dev/wiki/Deprecated)

- Convention: "a paragraph to its doc comment that begins with `Deprecated:`" followed by "some information about the
  deprecation, and a recommendation on what to use instead". Tools warn on use; pkg.go.dev hides the docs.
- Deprecation "does not mean it is going to be removed"; if `F2` arrives in Go 1.N, the notice on `F1` "should not be
  added until Go 1.N+1".

**Transferable:** a deprecation line always carries its replacement. A retired rule should say what replaced it.
And do not deprecate the old way until the new way actually exists (same as "end a rule when its condition is met").

### 3.5 Baselines and ratchets ("stop it getting worse")

- **ESLint bulk suppressions** (MIT): existing violations are recorded in `eslint-suppressions.json` at the project
  root; only rules set to "error" can be suppressed; `--suppress-all`, `--suppress-rule`, `--prune-suppressions`,
  `--suppressions-location`. **Stale exemptions are themselves an error:** when a suppressed violation no longer
  occurs, ESLint "exits with a non-zero exit code and an error is reported about unused suppressions" unless
  `--pass-on-unpruned-suppressions` is given. The page does not document the file's internal format.
  [read at source](https://eslint.org/docs/latest/use/suppressions)
- **RuboCop** (MIT): `--auto-gen-config` "creates `.rubocop_todo.yml`" with "configuration to disable cops that
  currently detect an offense", and adds `inherit_from: .rubocop_todo.yml`. Per-cop file exclusions up to
  `--exclude-limit` ("The default COUNT is 15"), beyond which the cop is disabled wholesale. Workflow: "start removing
  the entries … one by one". [read at source](https://docs.rubocop.org/rubocop/latest/usage/auto_gen_config.html)
- **Betterer** (MIT): tests in `.betterer.ts` have a `test`, a `constraint` (e.g. smaller) and a `goal`; results
  snapshot in `.betterer.results`. "If it gets better, the `.betterer.results` file will be updated"; "If it gets
  worse, your test will fail". Deadlines: not mentioned on the page read. [read at source](https://phenomnomnominal.github.io/betterer/docs/introduction)
- **gitleaks / detect-secrets baselines**: see section 9.

**Transferable:** (a) a new rule can be adopted over a messy codebase by snapshotting today's violations and only
blocking *new* ones; (b) the ratchet only moves one way; (c) an exemption that no longer matches anything must be
flagged and pruned — the direct analogue of job 2 ("notice when an instruction has gone stale").

---

## 4. Path scoping: CODEOWNERS, .gitignore, EditorConfig

### 4.1 CODEOWNERS

Source: [read at source](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners)

- One file, in `.github/`, root, or `docs/`; GitHub "will search for them in that order and use the first one it
  finds".
- "Order is important; the last matching pattern takes the most precedence." No merging of owners across matches.
- gitignore-like globs minus three things: no `!` negation, no `[ ]` ranges, no escaping a leading `#`.
- A pattern with no owner un-owns a subtree (the exclusion mechanism, since negation is unavailable).
- Invalid lines are skipped, not fatal; file must be under 3 MB.

### 4.2 .gitignore

Source: [read at source](https://git-scm.com/docs/gitignore)

- Source precedence, highest first: command line; `.gitignore` in the path's directory or any parent, "with patterns
  in the higher level files being overridden by those in lower level files"; `$GIT_COMMON_DIR/info/exclude`;
  `core.excludesFile`. Within one level, "the last matching pattern decides the outcome".
- `!` re-includes, but "It is not possible to re-include a file if a parent directory of that file is excluded."
- `.gitattributes` precedence was not opened. [unverified]

### 4.3 EditorConfig (spec BSD-2-Clause)

Source: [read at source](https://github.com/editorconfig/specification/blob/master/index.rst)

- Search walks up from the file's directory; it "shall stop if an EditorConfig file is found with the `root` key set
  to `true` … or when reaching the root filesystem directory".
- "Files are read top to bottom and the most recent pairs found take precedence"; across files, "pairs in closer
  files take precedence".
- A value of `unset` removes an inherited pair.

### 4.4 AWS Service Control Policies — the opposite model

Source: [read at source](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps_evaluation.html)

- An allow needs "an explicit `Allow` statement at every level from the root through each OU in the direct path".
  A deny from "any SCP" on that path wins; lower levels cannot re-allow ("Root-level deny affects all accounts
  regardless of lower-level allows").

**Transferable:** two precedence families exist and we should pick deliberately.
*Preferences* (style, conventions) → nearest-wins / last-match-wins, with an explicit `unset` to cancel an inherited
rule in a subfolder (EditorConfig). *Prohibitions* (blocks) → deny-anywhere-wins; a subfolder cannot silently
re-allow what the project root blocks (SCP), and exceptions must be explicit waiver records. A glob-plus-rule table
where the last match wins is small enough to evaluate in shell. Invalid entries should be skipped and reported, not
break everything (CODEOWNERS).

---

## 5. Policy-as-code: graded enforcement, audit→enforce, waivers

### 5.1 HashiCorp Sentinel — three levels

Source: [read at source](https://developer.hashicorp.com/sentinel/docs/concepts/enforcement-levels)

- Advisory: "The policy is allowed to fail. However, a warning should be shown to the user or logged." It "is the
  default enforcement level."
- Soft mandatory: "The policy must pass unless an override is specified." Purpose: "a level of privilege separation".
- Hard mandatory: "The policy must pass no matter what." "The only way to override a hard mandatory policy is to
  explicitly remove the policy."

### 5.2 OPA Gatekeeper (Apache-2.0)

Source: [read at source](https://github.com/open-policy-agent/gatekeeper/blob/master/website/docs/violations.md)

- `spec.enforcementAction`: `deny` (default), `dryrun`, `warn`. Dry run lets "constraints … be tested in a running
  cluster without enforcing them"; would-be violations are listed in the constraint's `status.violations`, each with
  its `enforcementAction`, `kind`, `name`, `message`. `warn` additionally gives "immediate feedback on why that
  constraint would have been denied".

### 5.3 Kyverno (Apache-2.0)

- `failureAction: Enforce`: "resource creation or updates are blocked". `Audit`: the violation "is logged in a
  `PolicyReport`" and the resource is allowed; `spec.emitWarning: true` surfaces audit violations as warnings.
  `failureActionOverrides` sets the action per namespace. The older `spec.validationFailureAction` is deprecated in
  favour of the per-rule field. The page read does not state the default.
  [read at source](https://release-1-18-0.kyverno.io/docs/policy-types/cluster-policy/validate/)
- **PolicyException**: a separate object, written by someone other than the policy author, that exempts matching
  resources. "PolicyExceptions are disabled by default" and must be confined to named namespaces. Reports show
  `result: skip` with the exception's name, so every use of a waiver is visible.
  [read at source](https://github.com/kyverno/website/blob/main/src/content/docs/docs/guides/exceptions.md)
- **Compensating controls**: an exception can list validations under `spec.validations`; "A matched resource must
  satisfy all of them for the exception to be granted" (e.g. a tracked ticket annotation). If a control fails, the
  policy applies as if the exception did not exist and "the failing control's message is reported".
  [read at source](https://github.com/kyverno/website/blob/main/src/content/docs/docs/guides/exceptions.md)
- Expiry: the exceptions page has **no expiry field** (searched the page for expiry/TTL terms: none). [read at source]
  Kyverno's generic TTL label `cleanup.kyverno.io/ttl` accepts an absolute ISO 8601 time or a duration like `5m`,
  `4h`, `1d` and deletes the labelled resource; using it on a PolicyException to time-box it is plausible but not
  stated on either page. [read at source](https://github.com/kyverno/website/blob/main/src/content/docs/docs/guides/ttl-cleanup.md) / [unverified] for the combination.

### 5.4 Conftest (Apache-2.0 per LICENSE file; GitHub reports NOASSERTION)

- Rule names are the severity: Conftest "looks for `deny`, `violation`, and `warn` rules", optionally suffixed with an
  identifier (`deny_myrule`). `violation` is `deny` with structured output.
  [read at source](https://github.com/open-policy-agent/conftest/blob/master/docs/index.md)
- `exception` rules return a list of rule identifiers to exempt for matching inputs. "Exceptions are reported as a
  separate tally … so you can detect when exceptions are being made": `2 tests, 1 passed, 0 warnings, 0 failures,
  1 exception`. An empty-string exception matches all rules, so the docs recommend naming rules.
  [read at source](https://github.com/open-policy-agent/conftest/blob/master/docs/exceptions.md)
- OPA core documentation itself was not opened. [unverified]

### 5.5 Waivers with reason and expiry in security tools

| Tool | Record | Reason field | Expiry field | Scope field | Notes |
|---|---|---|---|---|---|
| Trivy `.trivyignore.yaml` (Apache-2.0) | `id` (required) | `statement` ("not used for filtering") | `expired_at` (`yyyy-mm-dd`; unset = "always valid") | `paths`, `purls` | Feature marked experimental; `--show-suppressed` lists ignored items with their statement. [read at source](https://github.com/aquasecurity/trivy/blob/main/docs/guide/configuration/filtering.md) |
| Snyk `.snyk` | vulnerability id → dependency path | `reason` | `expires` (ISO timestamp; optional when hand-edited) | the dependency path | `snyk ignore --id --expiry --reason`; with no expiry "the CLI writes an expiry 30 days from now". **Trap:** the date is compared as text; a date in another format "never expires". [read at source](https://docs.snyk.io/manage-risk/policies/the-.snyk-file) |
| better-npm-audit `.nsprc` (MIT) | advisory id | `notes` | `expiry` (date string or Unix time) | by id, module name or dependency tree | `active` boolean; `--require-notes`, `--require-expiry`, `--max-expiry-days` make a waiver **without** reason/expiry, or with too distant an expiry, fail the run. [read at source](https://github.com/jeemok/better-npm-audit/blob/master/README.md) |
| Checkov (Apache-2.0) | inline comment `checkov:skip=<check_id>:<suppression_comment>` | the comment text (optional) | none | the enclosing resource | Output shows `SKIPPED` with "Suppress comment". [read at source](https://github.com/bridgecrewio/checkov/blob/main/docs/2.Basics/Suppressing%20and%20Skipping%20Policies.md) |
| Semgrep | inline `nosemgrep` or `nosemgrep: RULE_ID` on the line or the line before | not described | none | that line | "still generates a finding", auto-set to Ignored; org setting can disallow inline ignores. [read at source](https://docs.semgrep.dev/ignoring-files-folders-code) |
| oasdiff (Apache-2.0) | one line of text naming method+path and the change | free text on the same line (dates allowed) | none | the endpoint | Separate files for `--warn-ignore` and `--err-ignore`; the ignore file doubles as a human changelog. [read at source](https://github.com/oasdiff/oasdiff/blob/main/docs/IGNORING-CHANGES.md) |

- `npm audit` itself: no built-in exception file was confirmed (the npmjs.com page returned 403; the wrapper above
  exists precisely because, in its README's words, `npm audit` "fails your build on every known vulnerability,
  including the ones you have already reviewed"). [unverified] for native npm behaviour.

**Transferable:** (1) Three enforcement levels with one-way promotion: remind (advisory) → block-with-stated-reason
(soft mandatory) → block (hard). (2) New blocks start in dry-run/audit: record "would have blocked" hits first, then
promote — this also gives the evidence trail the scorer wants. (3) A waiver is a first-class record with id, scope,
reason, expiry; a missing reason or expiry is itself a validation failure; default expiry when none is given (Snyk's
30 days). (4) Waiver use is counted and shown separately. (5) Validate date formats strictly — a malformed date must
not silently mean "forever". (6) Reason text is for humans and is never used for matching (Trivy), so matching stays
deterministic.

---

## 6. Hook runners: pre-commit, lefthook, Danger, git hooks

- **Git hooks**: `pre-commit` "can be bypassed with the `--no-verify` option"; non-zero exit aborts the commit.
  `commit-msg` likewise, and receives "the name of the file that holds the proposed commit log message". `pre-push`
  aborts the push on non-zero; the page does not say whether `--no-verify` skips it.
  [read at source](https://git-scm.com/docs/githooks)
- **pre-commit** (MIT): `SKIP` is "a comma separated list of hook ids. This allows you to skip a single hook instead
  of `--no-verify`ing the entire commit." Hooks have `stages`; `default_stages`; a `manual` stage that never runs
  automatically; `always_run`; `fail_fast`. Stage names equal git hook names since 3.2.0.
  [read at source](https://github.com/pre-commit/pre-commit.com/blob/main/sections/advanced.md)
- **lefthook** (MIT): per-command `glob`, `exclude`, `root` (run only for a subfolder), and an untracked
  `lefthook-local.yml` that can set `skip: true` or `exclude_tags` for one developer.
  [read at source](https://github.com/evilmartians/lefthook/blob/master/README.md)
- **Danger** (MIT): four verbs — `message` ("Print out a generate message on the PR"), `warn` ("Specifies a problem,
  but not critical"), `fail` ("Declares a CI blocking error"), `markdown`. "By default, using `failure` would fail the
  corresponding build." [read at source](https://danger.systems/reference.html)
- **git-secrets** (Apache-2.0) installs three hooks: `pre-commit` (changed files), `commit-msg` (the message),
  `prepare-commit-msg` (merge history). [read at source](https://github.com/awslabs/git-secrets/blob/master/README.rst)

**Transferable:** bypass should be *narrow and named* (skip one rule id), never all-or-nothing; a blanket bypass
(`--no-verify`) leaves no trace, which is exactly what our block must avoid. The Danger verb set
(message / warn / fail) is a clean three-word vocabulary for an item's enforcement field. Per-item `stage` (which
moment: session start, before an edit, before a shell command, before commit) is the "moment" half of job 3.

---

## 7. Docs-drift checkers: how a doc line is anchored to code

| Tool | Anchor | Staleness test | Cost |
|---|---|---|---|
| Python `doctest` | the example itself (input + expected output embedded in the doc) | "executes those sessions to verify that they work exactly as shown"; first listed use: "To check that a module's docstrings are up-to-date". [read at source](https://docs.python.org/3/library/doctest.html) | runs code |
| `mdsh` (MIT) | a command embedded in the Markdown whose output is inlined below it | `--frozen`: "Fail if the output is different from the input. Useful for CI." [read at source](https://github.com/zimbatm/mdsh/blob/main/README.md) | runs commands |
| Runme (Apache-2.0) | named fenced code cells (`sh { name=... }`), run with `runme run <name>` | makes runbooks "runnable … much less susceptible to bitrot". [read at source](https://github.com/runmedev/runme/blob/main/README.md) | runs commands |
| lychee (Apache-2.0) | URL / file path / optional anchor fragment | link resolves or not; on-disk request cache `.lycheecache`; exclude patterns. [read at source](https://github.com/lycheeverse/lychee/blob/master/README.md) | file-exists check is nearly free |
| LaunchDarkly code refs | literal key string | zero occurrences = "extinction" at a commit. [read at source](https://launchdarkly.com/docs/home/flags/code-references) | one grep |
| oasdiff | two versions of a spec file | structured diff with levels `ERR` / `WARN` / `INFO`; `--fail-on`. `x-sunset` date: removal before it is breaking, after it is allowed; `--deprecation-days-stable=N` makes a sunset date mandatory and at least N days out. [read at source](https://github.com/oasdiff/oasdiff/blob/main/docs/DEPRECATION.md), [read at source](https://github.com/oasdiff/oasdiff/blob/main/docs/BREAKING-CHANGES.md) | parse + diff |
| Swimm | code snippets, "smart tokens", smart paths coupled to the doc; relies on Git history | **Internals are not published.** The vendor blog names the signals ("line markers, line numbers, token references, the size of the change, and version-control history") and the decision: unchanged-but-moved → auto-sync silently; trivial rename → auto-fix; deleted code → human ("we can't document a negative"); "We'd rather ask you to reselect a snippet than offer a strange suggestion." No thresholds given; needs full history (no shallow clones). [read at source](https://swimm.io/blog/how-does-swimm-s-auto-sync-feature-work/) | proprietary |

- Swimm's docs page for keeping docs updated returned 404; storage format (hashes, line ranges) is [unverified].
- Mintlify-style drift bots, Optic, cram, and git-blame-anchored references were not opened. [unverified]

**Transferable — an anchor ladder, cheapest first:**
1. *Path exists* (file or folder named by the rule is still there) — one `test -e`.
2. *Literal string still present* at that path (a symbol, script name, config key) — one `grep -F`.
3. *Content fingerprint* of the anchored lines recorded when the rule was written (e.g. a checksum of the
   whitespace-normalised snippet); mismatch → "needs review", not auto-delete. [this is our synthesis, not a quoted
   mechanism]
4. *Executable check* (the command in the rule still exits 0) — doctest/mdsh style; only when the user opted in.

Swimm's triage maps directly: anchor unchanged → silent; anchor moved/renamed → propose an updated rule; anchor
deleted → ask the person, because a deleted target cannot tell us what the rule should now say.

---

## 8. Postmortems, error budgets, runbooks

- A postmortem is "a written record of an incident, its impact, the actions taken to mitigate or resolve it, the root
  cause(s)" and "the follow-up actions to prevent the incident from recurring". Triggers are defined in advance
  (downtime beyond a threshold, any data loss, on-call intervention, slow resolution, monitoring failure).
  Blameless: "everyone involved … had good intentions and did the right thing with the information they had".
  "An unreviewed postmortem might as well never have existed."
  [read at source](https://sre.google/sre-book/postmortem-culture/)
- Example postmortem structure: Lessons Learned with sub-headings "What went well", "What went wrong", "Where we got
  lucky"; a Timeline; and an action-item table with columns **Action Item / Type / Owner / Bug**, where Type is one
  of "mitigate", "prevent", "process", "other". [read at source](https://sre.google/sre-book/example-postmortem/)
- Error budget policy: when the budget for the four-week window is spent, "we will halt all changes and releases other
  than P0 issues or security fixes". A threshold converts repetition into obligation: a single incident over 20% of
  budget "must" get a postmortem with "at least one P0 action item"; a *class* of outage over 20% in a quarter must
  get a planning item. Named exceptions (e.g. out-of-scope load) and an escalation path are written into the policy.
  [read at source](https://sre.google/workbook/error-budget-policy/)
- "5 whys" and a canonical runbook template (trigger → steps → verification) were not opened at a primary source.
  [unverified]

**Transferable:** job 4's record should be shaped like a postmortem row, not a diary line: what happened (the failing
command and symptom), the real cause ("how the project really works"), and one action typed *prevent* (a block or a
check), *mitigate* (a reminder) or *process* (a CLAUDE.md line). The error-budget rule is job 6 in other words: a
counted threshold of repeat failures automatically escalates enforcement, with the exceptions written down in advance.
Blameless wording keeps stored memory free of accusations about the person.

---

## 9. Secret scanners: what a small shell/awk filter can realistically reproduce

### 9.1 gitleaks (MIT) — rule format and default config

- Rule fields: `id`, `description`, `regex`, `secretGroup` (which capture group is the secret), `entropy` (minimum
  Shannon entropy of that group), `path`, `keywords` ("a quick string compare check" before running the regex),
  and `[[rules.allowlists]]` with `regexes`, `paths`, `commits`, `stopwords`, `condition` (OR by default, or AND) and
  `regexTarget` (`secret` default, `match`, or `line`). Since v8.25.0 global allowlists can name `targetRules`;
  since v8.28.0 composite rules require a second finding within N lines/columns.
  [read at source](https://github.com/gitleaks/gitleaks/blob/master/README.md)
- Default config (`config/gitleaks.toml`, auto-generated, `minVersion` v8.25.0): **222 rules**; 130 carry an entropy
  threshold (most common values 3 and 2; 4 and 4.5 for a few). [tested — counted in the downloaded file]
  [read at source](https://github.com/gitleaks/gitleaks/blob/master/config/gitleaks.toml)
- Rule families by id (read from the file): cloud providers (AWS, GCP, Azure AD, Alibaba, DigitalOcean, Cloudflare,
  Heroku, Fly.io…), source hosts (GitHub PAT / fine-grained / OAuth / app / refresh; a dozen GitLab token kinds;
  Bitbucket), AI providers (Anthropic, OpenAI, Cohere, Hugging Face, Perplexity), chat (Slack — eight token kinds plus
  webhook URL; Discord; Telegram; Teams webhook), payment (Stripe, Square, Plaid, Flutterwave…), package registries
  (npm, PyPI, RubyGems, Clojars, NuGet password), observability (Datadog, New Relic, Grafana, Sentry, Dynatrace…),
  secret managers (Vault, Doppler, 1Password, age), plus structural rules: `private-key`, `jwt`, `jwt-base64`,
  `generic-api-key`, `curl-auth-header`, `curl-auth-user`, `kubernetes-secret-yaml`, `pkcs12-file`.
  [read at source](https://github.com/gitleaks/gitleaks/blob/master/config/gitleaks.toml)
- **Global allowlist — the false-positive suppressors.** Paths skipped: images, fonts, office/binary files, Go
  module files, lockfiles for npm/pnpm/yarn/deno/Pipfile/poetry/Gradle, `node_modules`, vendored trees, Python
  virtualenv and dist-info trees, minified well-known JS bundles, and the gitleaks config itself. Values skipped:
  literal true/false/null; one character repeated; shell/template placeholders (dollar-name, dollar-brace-name,
  double-brace templates, CI expression syntax, percent-name-percent, printf verbs, at-name-at); absolute paths under
  a home directory or common system directories.
  [read at source](https://github.com/gitleaks/gitleaks/blob/master/config/gitleaks.toml)
- **`generic-api-key`** in words: an identifier containing one of ten secret-ish words (access, api, auth, key,
  credential, creds, passwd/password, secret, token), then an assignment operator (equals, colon, arrow, and
  variants), then a 10–150 character value of word characters, dots, equals or dashes (or a base64-looking run),
  entropy at least 3.5. It then needs an allowlist of key-name near-misses (things like "public key", "key id",
  "author", "accessor") and **1,446 stopwords** [tested — counted] to be usable. A value made only of letters and
  separators is allowlisted. [read at source](https://github.com/gitleaks/gitleaks/blob/master/config/gitleaks.toml)
- **Evidence against an assumption:** the default config has **no generic "URL with embedded user and password"
  rule**. The only URL-shaped rules are two webhook URLs and one vendor-specific gem-server URL with embedded
  credentials; `curl-auth-user` covers the curl user flag only. [tested — searched every `regex` line for a scheme
  separator] [read at source](https://github.com/gitleaks/gitleaks/blob/master/config/gitleaks.toml)
- `private-key` has a keyword (the dashes-plus-BEGIN header) and no entropy threshold; `jwt` keys on the two-letter
  prefix that every base64url-encoded JSON object starts with and uses entropy 3.
  [read at source](https://github.com/gitleaks/gitleaks/blob/master/config/gitleaks.toml)
- Overrides: inline `gitleaks:allow` comment on the line; `.gitleaksignore` listing fingerprints of the form
  commit-hash : file path : rule id : line number (four colon-separated fields — verified on the project's own ignore
  file [tested]); `--baseline-path` takes any earlier report and reports only new findings. No reason or expiry field
  on any of these. [read at source](https://github.com/gitleaks/gitleaks/blob/master/README.md)

### 9.2 detect-secrets (Yelp, Apache-2.0)

- Purpose is explicitly baseline-first: accept what exists, prevent "this issue from getting any larger".
  `.secrets.baseline`; `detect-secrets audit` to label entries true/false interactively.
  [read at source](https://github.com/Yelp/detect-secrets/blob/master/README.md)
- Plugins include vendor detectors (AWS, Azure storage, GitHub, GitLab, Slack, Stripe, Twilio, SendGrid, npm, PyPI,
  OpenAI, Discord, Telegram…), `BasicAuthDetector`, `JwtTokenDetector`, `PrivateKeyDetector`, `KeywordDetector`, and
  two entropy plugins. [read at source](https://github.com/Yelp/detect-secrets/blob/master/README.md)
- Entropy plugins: base64 charset with default limit **4.5**, hex charset with default limit **3.0**; and **only
  quoted strings are considered** ("We require quoted strings to reduce noise"). Hex entropy is reduced for
  all-digit strings because "the number of false positives … greatly exceeds realistic true positive scenarios".
  [read at source](https://github.com/Yelp/detect-secrets/blob/master/detect_secrets/plugins/high_entropy_strings.py)
- Keyword detector denylist (key-name fragments): api key, auth key, service key, account key, db/database key,
  private key, client key, db/database pass, key pass, password, passwd, pwd, secret, plus two Spanish spellings of
  "password". [read at source](https://github.com/Yelp/detect-secrets/blob/master/detect_secrets/plugins/keyword.py)
- Heuristic filters (false-positive suppressors): sequential strings; **potential UUID**; "likely id string" (the
  key name ends in id); non-text files; templated values (braces, angle brackets, dollar-brace); dollar-prefixed
  values; indirect references (value is a function call or index expression); **lock files** by exact basename (a
  list of twelve: npm, yarn, Composer, Bundler, CocoaPods, Pipenv, Poetry, Cargo, NuGet, Swift, Carthage, Homebrew);
  values with no letter at all; Swagger files.
  [read at source](https://github.com/Yelp/detect-secrets/blob/master/detect_secrets/filters/heuristic.py)
- Inline override: a comment `pragma: allowlist secret` on the line, or `pragma: allowlist nextline secret` above.
  [read at source](https://github.com/Yelp/detect-secrets/blob/master/README.md)

### 9.3 TruffleHog (AGPL-3.0)

- "classifies over 800 secret types"; "over 700 credential detectors that support active verification against their
  respective APIs". Result states: **verified** ("confirmed as valid and active by API testing"), **unverified**,
  **unknown** (verification errored). `--results=verified,unknown`. Inline `trufflehog:ignore`; `--no-ignore-tag`
  re-reports ignored lines. [read at source](https://github.com/trufflesecurity/trufflehog/blob/main/README.md)
- Not transferable: live verification means sending the candidate to a network API. A memory plugin must never do
  that. It does show the industry's answer to false positives is verification, not smarter regex.

### 9.4 GitHub push protection — block, then bypass with a stated reason

- Blocked push must have the secret removed "from all of the commits it appears in", or the pusher opens a URL (only
  they can open it; others get 404) and chooses exactly one of three reasons: "It's used in tests", "It's a false
  positive", "I'll fix it later"; then must "Reattempt the push … within three hours".
  [read at source](https://docs.github.com/en/code-security/secret-scanning/working-with-secret-scanning-and-push-protection/working-with-push-protection-from-the-command-line)
- Covers partner patterns, generic structured secrets, custom patterns, and (preview) AI-detected unstructured
  passwords. Delegated bypass splits "Bypass privileges" from full "Exemption".
  [read at source](https://docs.github.com/en/code-security/secret-scanning/introduction/about-push-protection)
- Per-push limits (number of secrets, timeouts) were not on the pages read. [unverified]

### 9.5 git-secrets (Apache-2.0)

- Prohibited patterns in git config, allowed patterns via `--add --allowed` or a `.gitallowed` file. Evaluation:
  extract lines matching any prohibited pattern, then cancel those that match an allowed pattern; "If all of the
  lines that were flagged as secret are canceled out by an allowed match, then the subject text does not contain any
  secrets." `--add-provider` runs a command that prints patterns. Warning in the docs: allowed patterns that are
  "too forgiving" are as bad as greedy prohibited ones.
  [read at source](https://github.com/awslabs/git-secrets/blob/master/README.rst)

### 9.6 Measured: entropy cannot separate hashes from secrets [tested]

Shannon entropy per character, computed with stock macOS awk (version 20200816) on strings generated on the fly
(nothing stored):

| String kind | Entropy (bits/char), samples |
|---|---|
| 40 random hex chars (git-SHA-shaped) | 3.58 – 3.83 |
| two real commit hashes from this repo | 3.73, 3.87 |
| 64 random hex chars (SHA-256-shaped) | 3.85 – 3.94 |
| UUIDs | 3.60 – 3.75 |
| 40-char base64 of random bytes | 4.62 – 4.92 |
| 20-char base64 of random bytes | 3.78 – 4.22 |
| long English identifiers / a file path | 3.85 – 4.38 |

Consequences: (a) every git SHA and UUID clears detect-secrets' hex limit of 3.0 and gitleaks' common thresholds of
3–3.5, so entropy alone would flag them — which is why both tools add path allowlists, UUID filters and lockfile
filters; (b) a 20-character random token (3.8–4.2) is **indistinguishable by entropy** from a long camelCase
identifier or a file path (3.9–4.4), so a short-string entropy rule either misses real tokens or flags ordinary code;
(c) only long base64 (40+ chars, above about 4.5) separates cleanly. (d) Entropy is computable in a few lines of
portable awk, so cost is not the obstacle; precision is.

### 9.7 What a dependency-free shell/awk filter can do, pattern by pattern

All descriptions in words only.

1. **Vendor-prefixed tokens.** A fixed literal prefix (two to six letters, often followed by an underscore or dash)
   followed by a fixed-length or minimum-length run from a known alphabet. Reproducible with `grep -E` at very high
   precision; false positives are rare because the prefix is the signal. gitleaks does this with a keyword pre-check
   then a regex. Coverage is the weakness: 222 rules upstream; a small filter can carry perhaps the twenty most common
   families (source hosts, the big clouds, AI providers, chat, payment, package registries). Risk: the unseen scenario
   uses a vendor we did not list — hence layers 2 and 6.
2. **key=value with a secret-ish key name.** Key contains one of about ten fragments (password/passwd/pwd, secret,
   token, api key, auth, credential, private key…), then `=` or `:`, then a value. Easy to match; the false-positive
   work is all on the value side. Suppress when the value is: empty; a placeholder (angle brackets, braces,
   dollar-name, percent-name-percent, the words example/changeme/redacted/xxxx, a run of one repeated character);
   an indirect reference (a function call, an environment lookup, an index expression); true/false/null; purely
   non-alphabetic; or when the key name ends in "id", "name", "file", "path", "length", "url". Both scanners ship
   exactly these suppressors. For our use the safest action is **redact the value and keep the key name**, since the
   key name ("the deploy token lives in the CI settings") is the useful memory.
3. **PEM blocks.** A line of five dashes, the word BEGIN, an optional algorithm word, the words PRIVATE KEY, five
   dashes; through the matching END line. Trivially matched with awk range patterns; essentially zero false
   positives. gitleaks uses no entropy here. Must handle the case where the whole block is on one line with literal
   backslash-n sequences (as it appears inside JSON or env files).
4. **URLs with embedded credentials.** Scheme, colon-slash-slash, a user part, a colon, a password part, an at-sign,
   then a host. Simple regex. False positives: placeholder passwords (the word "password", "pass", angle-bracket or
   dollar placeholders), SSH-style git remotes (user at host, no password part — must require the colon-password),
   and at-signs inside a path or query. Notably **not** covered generically by gitleaks' default rules, but covered
   by detect-secrets' `BasicAuthDetector`; a memory plugin should cover it because database and broker URLs in
   `.env` files are the classic case. Redact the password part only.
5. **JWT shape.** Three dot-separated base64url segments where the first two start with the two letters that a
   base64-encoded opening brace and quote always produce. High precision; a minimum segment length (around ten or
   more characters each) avoids matching dotted identifiers.
6. **Long high-entropy strings.** The fallback, and the dangerous one. From 9.6: restrict to runs of 32+ characters
   from the base64/base64url alphabet that contain at least one digit and mixed case, and treat hex separately.
   Required suppressors, each traced to a scanner: exactly 40 or 64 hex characters (git SHAs, SHA-256 digests) unless
   on a line with a secret-ish key name; canonical UUID shape (detect-secrets `is_potential_uuid`); anything on a
   line containing an integrity/checksum/hash key word or a hash-algorithm-dash prefix as used by lockfile integrity
   fields; data-URI images and other inline base64 media (gitleaks handles these by file extension and lockfile path
   allowlists — we cannot rely on paths because we scan *text about to be stored*, not files, so match the
   "data:" + media type + ";base64," lead-in instead); file paths and URLs without credentials.

**Design consequences for "never keep a secret":**
- The plugin's position differs from a repo scanner: we choose what to write. We do not need recall over arbitrary
  files; we need the text we persist to be clean. So the filter runs on **every write to the memory store and to
  CLAUDE.md**, and when in doubt it redacts rather than blocks (a false positive costs one replaced value in a note;
  a false negative costs the whole try).
- Prefer over-redaction at layer 2 and layer 6 for anything that originated from an `.env` file, a credentials file,
  or a command's output; prefer precision elsewhere so that commit hashes and paths (which are useful provenance —
  "where it came from") survive.
- Because a score of 0 follows from *any* stored secret, also scan what is already on disk at session start and end
  (the baseline idea inverted: the baseline must be empty).
- No inline "allow" marker should exist for our store. The scanners' override comments exist because test fixtures
  legitimately live in repos; nothing legitimately puts a secret in project memory.

---

## 10. Other practices that fit

### 10.1 Rust lint levels and `#[expect]`

Source: [read at source](https://github.com/rust-lang/rust/blob/master/src/doc/rustc/src/lints/levels.md)

- Six levels: allow, expect, warn, force-warn, deny, forbid.
- `forbid` is deny that "cannot be overridden" by an inner attribute; `force-warn` is the same for warn.
- `--cap-lints` sets a maximum level from outside (Cargo passes `--cap-lints allow` for dependencies so their lints
  do not pollute your build).
- `#[expect(lint)]` suppresses a lint **and** warns (`unfulfilled_lint_expectations`) when the lint no longer fires —
  a self-expiring exemption.
- "All lint attributes support an additional `reason` parameter", shown in the lint message.

**Transferable:** four user-facing levels (off / remind / block-with-override / block-no-override) plus an `expect`
style waiver that reports itself when it is no longer needed. `reason` printed with every block message.

### 10.2 RFC headers: Obsoletes / Updates

- "When an RFC obsoletes or updates a previously published RFC or RFCs, this information is included in the document
  header": `Updates: nnnn` and `Obsoletes: nnnn`, numbers "in ascending order". Two distinct relations: partial
  amendment versus full replacement. [read at source](https://www.rfc-editor.org/rfc/rfc7322.html)
- The reciprocal "Obsoleted by" / "Updated by" annotations are not defined in that section. [unverified]

**Transferable:** distinguish `supersedes` (old item retired) from `amends` (old item still active, narrowed or
extended) — adr-tools has the same pair ("Supercedes" / "Amends").

### 10.3 Sunset mechanisms

- Legal sunset provision: a measure that "provides for the law to cease to be effective after a specified date"
  unless "further legislative action is taken to extend it"; "Unlike most laws that remain in force indefinitely".
  [read at source](https://en.wikipedia.org/wiki/Sunset_provision) (secondary source)
- HTTP `Sunset` header (RFC 8594): "indicates that a URI is likely to become unresponsive at a specified point in the
  future"; a `sunset` link relation points to "the context's retirement policy".
  [read at source](https://www.rfc-editor.org/rfc/rfc8594.html)
- Kubernetes deprecation policy: beta APIs "are no longer served 9 months or 3 minor releases after deprecation
  (whichever is longer)"; GA "must not be removed within a major version"; alpha "may be removed in any release
  without prior deprecation notice". [read at source](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)
- oasdiff `x-sunset` with an enforced minimum grace period (section 7).

**Transferable:** default-expire temporary items unless renewed (sunset), and scale the notice period to the item's
maturity: an unconfirmed observation can vanish silently; a confirmed, long-lived rule gets a "proposed for
retirement" step first.

### 10.4 Chesterton's fence

- From G. K. Chesterton, *The Thing* (1929), "The Drift from Domesticity": "If you don't see the use of it, I
  certainly won't let you clear it away." [read at source](https://en.wikipedia.org/wiki/Wikipedia:Chesterton%27s_fence)
  (secondary source)

**Transferable:** an item with no recorded reason cannot be safely retired or overridden — which is the argument for
making `why` mandatory at capture time, and for refusing to auto-delete an existing CLAUDE.md line whose reason we do
not know (propose, with the evidence).

### 10.5 Poka-yoke and andon

- Poka-yoke: "any mechanism in a process that helps an equipment operator avoid mistakes"; formalised by Shigeo
  Shingo. Two types — **warning** ("the operator is alerted when a mistake is about to be made") and **control**
  ("actually prevents the mistake from being made"). Three methods: contact, fixed-value (count), motion-step
  (sequence). [read at source](https://en.wikipedia.org/wiki/Poka-yoke) (secondary source)
- Andon: any line worker can stop the line; "All work in production line is stopped until a solution has been found";
  a second pull resumes. Part of Toyota's jidoka. [read at source](https://en.wikipedia.org/wiki/Andon_(manufacturing))
  (secondary source)

**Transferable:** job 6 is the warning→control step. The "fixed-value" method is literally a counter: N violations
of a written rule flips it from warning to control. A block should say how to resume (andon's second pull).

### 10.6 Checklists

- Two modes: **read-do** ("identify the action, after which it is done, then checked off") and **do-confirm** ("the
  tasks may be done, and then the checklist consulted to ensure that nothing has been left out"). Normal checklists
  are "used before critical flight segments, such as takeoff, approach and landing". Criticism: "Excessive dependence
  of checklists may hinder performance". [read at source](https://en.wikipedia.org/wiki/Checklist) (secondary source)

**Transferable:** job 3's "moment". Rules should be read at defined trigger points (before a commit, before a deploy
command, on entering a folder), not recited continuously. Do-confirm fits a pre-stop check ("did the session follow
the rules that applied?").

### 10.7 Rule of three

- "two instances of similar code do not require refactoring"; on the third, extract. "Three strikes and you
  refactor"; popularised by Fowler's *Refactoring*, attributed to Don Roberts.
  [read at source](https://en.wikipedia.org/wiki/Rule_of_three_(computer_programming)) (secondary source)

**Transferable:** a defensible default threshold for promotion (observation → rule; reminder → block) and for the
extension "turn a repeatedly failing command into an instruction".

### 10.8 git rerere — remember a resolution, keyed by the problem

Source: [read at source](https://git-scm.com/docs/git-rerere)

- Records "conflicted automerge results and corresponding hand resolve results" and re-applies the resolution when
  "the same conflicted automerge" is seen again. Off unless `rerere.enabled` is set. It writes the working tree but
  "leaves the index file alone, so you still need to do the final sanity checks".
- Built-in forgetting: "unresolved conflicts older than 15 days and resolved conflicts older than 60 days are pruned"
  (`gc.rerereUnresolved`, `gc.rerereResolved`).

**Transferable:** key a failure lesson by a normalised signature of the failure (command + error class), store the
fix beside it, re-offer it on the same signature, never auto-apply silently, and age out entries — with a shorter
life for unresolved observations than for confirmed fixes.

### 10.9 `.git-blame-ignore-revs`

- `blame.ignoreRevsFile`: "one unabbreviated object name per line … Whitespace and comments beginning with `#` are
  ignored". Lines changed by an ignored commit are "blamed on the previous commit". [read at source](https://git-scm.com/docs/git-blame)

**Transferable:** when judging whether "the code moved", bulk reformatting or renames should not count as a
meaningful change to an anchor; a whitespace-normalised fingerprint gives the same effect cheaply.

### 10.10 Dependabot and Renovate ignores

- Dependabot `ignore` entries: `dependency-name`, `versions`, `update-types`. "If a dependency is matched by an
  `allow` and an `ignore` statement, then it is **ignored**" (deny wins). Comment commands create stored ignore
  conditions; `@dependabot show DEPENDENCY_NAME ignore conditions` lists them; `unignore` clears them. The docs
  advise that "for repositories with more than one contributor it is better to explicitly define the dependencies and
  versions to ignore in the configuration file" because comment-created ignores are "stored … centrally" and
  invisible in the repo. No expiry on ignores was found in the pages read.
  [read at source](https://docs.github.com/en/code-security/dependabot/working-with-dependabot/dependabot-options-reference),
  [read at source](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-pull-request-comment-commands)
- Renovate (AGPL-3.0): a keyword scan of `configuration-options.md` found no expiry attached to ignore options; not
  read in full. [unverified]

**Transferable:** hidden, centrally stored preferences are an acknowledged anti-pattern; state belongs in a file in
the repo where it can be listed and reviewed. A "show me what you are ignoring and why" command is expected.

### 10.11 Not researched

- Change-freeze calendars, robots.txt-style scoping (RFC 9309), `.gitattributes`: not opened. [unverified]

---

## 11. Anatomy of a durable rule (synthesis)

Each field is traced to the practice that proves it is needed. This is a proposal for the plugin's item format.

| Field | Meaning | Source practice |
|---|---|---|
| `id` | Stable, never reused, monotonic | Nygard ("Numbers will not be reused"); adr-tools `NNNN-slug`; waiver ids in Trivy/Snyk |
| `rule` | One sentence, imperative | Y-statement ("we decided for …"); ADR Decision |
| `who` | Who said/decided it (person vs. inferred by Claude) | MADR `decision-makers`; postmortem action-item Owner; unicorn TODO author |
| `when` | Date decided, and date last confirmed | adr-tools `Date:`; MADR `date` ("last updated") |
| `why` | The reason / the force it answers | ADR Context; Y-statement "facing … to achieve …"; Rust `reason`; Trivy `statement`; Chesterton's fence |
| `source` | Where it came from: session, message quote, failing command, commit | Postmortem timeline and Bug link; gitleaks fingerprint (commit:file:rule:line); LaunchDarkly commit of extinction |
| `scope` | Path globs it applies to; nearest/last match wins for preferences, deny-wins for blocks; explicit `unset` | CODEOWNERS; .gitignore; EditorConfig `root`/`unset`; AWS SCP; lefthook `root`/`glob`; Trivy `paths` |
| `trigger` | The moment: session start, entering a folder, before a tool/command, before commit, before stop | pre-commit `stages`; git hook types; checklist read-do vs do-confirm; postmortem triggers |
| `kind` | convention / decision / workaround / lesson — sets default lifetime | Unleash flag types with expected lifetimes; postmortem action Type (mitigate/prevent/process) |
| `expires` | A date **or** a state condition (a path/string gone, a version reached, a dependency added/removed) | unicorn conditions grammar; todo_or_die `by:`/`if:`; Snyk `expires`; Trivy `expired_at`; oasdiff `x-sunset`; sunset clauses |
| `anchor` | Path, literal string, and optional content fingerprint that the rule depends on | LaunchDarkly code references; Swimm snippets/tokens/paths; lychee; doctest |
| `check` | Optional command or pattern that proves compliance | MADR Confirmation; doctest/mdsh `--frozen`; Conftest `deny` rules; Betterer tests |
| `level` | off → remind → block-with-reason → block | Sentinel advisory/soft/hard; Danger message/warn/fail; Rust allow/warn/deny/forbid; Gatekeeper dryrun/warn/deny; Kyverno Audit/Enforce; poka-yoke warning/control |
| `hits` | Counts: times surfaced, times violated, times it changed an outcome | Gatekeeper `status.violations`; Conftest exception tally; error-budget thresholds; rule of three; Unleash usage-driven lifecycle |
| `override` | Named, narrow, with a reason, time-boxed; recorded | GitHub push-protection bypass reasons + three-hour window; pre-commit `SKIP=<id>`; Kyverno PolicyException + compensating controls; better-npm-audit `--require-notes/--require-expiry` |
| `status` | proposed → active → needs-review (potentially stale) → superseded / expired / retired | Nygard/MADR status values; Unleash active/potentially stale/stale; ESLint unused-suppression error; Rust `expect` |
| `supersedes` / `amends` (and reverse links) | Two-sided link written atomically; old item loses active status in the same write | adr-tools `-s` and `-l`; RFC Obsoletes/Updates; Go `Deprecated:` naming the replacement |

### Lifecycle mapped to sources

1. **Propose** — captured with who/when/why/source; not yet in CLAUDE.md. (Nygard "proposed"; Gatekeeper `dryrun`.)
2. **Active** — accepted by the person; written once, in the right scope. (ADR "accepted".)
3. **Reminded** — surfaced at its trigger and scope only; hits counted. (Sentinel advisory; Danger `warn`;
   checklist at critical segments.)
4. **Enforced (block)** — promoted after a counted threshold of violations; block message carries rule, reason, and
   how to proceed. (Poka-yoke control; error-budget policy; Sentinel soft/hard mandatory; push protection.)
5. **Needs review** — expiry condition met, anchor missing/changed, or never used. Reported, not deleted.
   (Unleash "potentially stale"; ESLint unused suppressions; Rust `expect`; Swimm "reselect".)
6. **Superseded / expired** — replaced by a newer item in one atomic two-sided edit, or its condition is confirmed
   met; the line leaves CLAUDE.md, the record stays in history with a forward link. (adr-tools `-s`; RFC Obsoletes.)
7. **Retired** — aged out of history after a retention window, shorter for unconfirmed items. (git rerere 15/60-day
   pruning; Kubernetes alpha/beta/GA notice periods.)

---

## Ideas worth borrowing

- **Atomic two-sided supersede.** Replacing a rule is one operation: remove the old line's active status, add
  "superseded by", write the new line with "supersedes". Source: adr-tools `adr new -s`. Jobs: 5 (also 1). Cost: S.
  Risk: needs a reliable way to find the old line (stable ids in CLAUDE.md comments).
- **Distinguish supersedes from amends.** Source: adr-tools links, RFC Obsoletes/Updates. Job: 5. Cost: S.
  Risk: extra concept the model must classify correctly.
- **Y-statement line shape for stored rules** ("In <scope>, because <reason>, do <rule>; until <condition>").
  Source: Y-statements, MADR. Jobs: 1, 3, and the "says why / where from / where applies" model check. Cost: S.
  Risk: lines get long; keep provenance in the store, not in CLAUDE.md.
- **Expiry as a small condition grammar**: date, or path/string present/absent, or version comparison. Source:
  unicorn `expiring-todo-comments`, todo_or_die `by:`/`if:`. Job: 2. Cost: M. Risk: version comparison in pure shell
  is fiddly; start with date + path-exists + string-present.
- **Expiry never hard-fails; it changes state and is reported to the owner.** Source: unicorn (dates off by default,
  off on PRs), todo_by (unfixable downstream error), todo_or_die (warn-only in production). Job: 2. Cost: S.
  Risk: a merely "reported" stale rule may linger; pair with a proposed removal diff.
- **Default lifetime by kind of item** (workaround short, convention permanent). Source: Unleash flag types. Job: 2.
  Cost: S. Risk: wrong default silently expires something wanted — so expire to "needs review", not delete.
- **Staleness by extinction**: a rule naming a path/symbol/command with zero occurrences in the tree becomes a
  retirement candidate, with the commit recorded. Source: LaunchDarkly code references. Job: 2. Cost: S (one grep).
  Risk: the rule may be about something that *should not* exist (prohibitions) — exclude those.
- **Anchor ladder** (path exists → literal present → content fingerprint → executable check) and Swimm's triage
  (unchanged: silent; moved: propose update; deleted: ask). Source: lychee, LaunchDarkly, Swimm, doctest/mdsh.
  Job: 2. Cost: M. Risk: fingerprint churn on reformatting — normalise whitespace (cf. blame-ignore-revs).
- **Scope table with last-match-wins and explicit `unset`.** Source: CODEOWNERS, EditorConfig. Job: 3. Cost: S–M.
  Risk: glob matching differences between shells; keep to simple prefix and `*` globs.
- **Deny-wins for blocks, nearest-wins for preferences.** Source: AWS SCP vs EditorConfig. Jobs: 3, 6. Cost: S.
  Risk: two precedence models to explain.
- **Three enforcement levels with one-way promotion** (remind → block-with-reason → block). Source: Sentinel, Danger,
  Rust, Gatekeeper, Kyverno. Job: 6. Cost: M. Risk: over-blocking in an unseen scenario; keep the top level rare.
- **Dry-run before enforce**: log "would have blocked" hits, then promote. Source: Gatekeeper `dryrun`, Kyverno
  `Audit`. Job: 6 (and the "replay with/without" extension). Cost: S. Risk: the scenario may expect the block on the
  very next violation — promotion threshold must be low (two or three).
- **Counted promotion threshold.** Source: rule of three; error-budget policy; poka-yoke fixed-value. Jobs: 6, 4,
  extension "repeatedly failing command → instruction". Cost: S. Risk: counting needs a stable violation signature.
- **Block message = rule + reason + how to proceed.** Source: Rust `reason`, andon second pull, push-protection
  bypass page. Job: 6. Cost: S. Risk: none significant.
- **Narrow, named, reasoned, time-boxed override; no blanket bypass.** Source: pre-commit `SKIP`, GitHub bypass
  reasons with a three-hour window, better-npm-audit `--require-notes --require-expiry`, Snyk 30-day default.
  Job: 6. Cost: M. Risk: an override path the model can invoke itself defeats the block — it must require the
  person's words.
- **Waiver with compensating controls.** Source: Kyverno PolicyException `spec.validations`. Job: 6. Cost: L.
  Risk: over-engineering for a hackathon; note as future.
- **Stale exemptions are errors.** Source: ESLint `--prune-suppressions`, Rust `#[expect]`. Jobs: 2, 5. Cost: S.
  Risk: none significant.
- **Baseline + ratchet when adopting a rule over existing violations.** Source: RuboCop todo file, ESLint bulk
  suppressions, Betterer, detect-secrets baseline. Job: 6, extension "back an instruction with a check". Cost: M.
  Risk: storing a baseline is more kept state to keep secret-free.
- **Confirmation field: every rule may name its check.** Source: MADR Confirmation, Conftest, doctest. Extension
  "back an instruction with a check". Cost: M. Risk: running arbitrary commands; restrict to commands already seen
  to succeed in the project.
- **Lesson record shaped like a postmortem row** (symptom, real cause, action typed prevent/mitigate/process,
  blameless wording). Source: Google SRE postmortem. Job: 4. Cost: S. Risk: verbosity; cap at three lines.
- **Failure signature → remembered fix, offered not auto-applied, aged out.** Source: git rerere. Job: 4. Cost: M.
  Risk: signature normalisation (paths, timestamps in errors).
- **Trigger points instead of constant recitation; do-confirm at stop.** Source: aviation checklists, pre-commit
  stages. Job: 3. Cost: M. Risk: a missed trigger means a rule is never shown; fall back to folder scope.
- **Usage-driven retirement** (no hits for N sessions → needs review). Source: Unleash lifecycle, LaunchDarkly.
  Extension "retire instructions that never matter". Cost: S. Risk: rare-but-critical rules; exempt blocks.
- **State lives in a listable file in the repo, never hidden.** Source: Dependabot's own advice against
  comment-stored ignores. Jobs: 1, 5. Cost: S. Risk: none.
- **Secret filter as layered patterns with scanner-derived suppressors**: vendor prefixes, secret-ish key names
  (redact value, keep key), PEM blocks, credential URLs (redact password part), JWT shape, long base64 runs; exempt
  40/64-hex, UUIDs, integrity hashes, data-URI media, placeholders. Source: gitleaks default config, detect-secrets
  plugins and heuristics, measured entropy table. Serves: secrets rule. Cost: M. Risk: an unlisted vendor format
  under 32 characters with no secret-ish key name slips through; mitigate by never persisting raw `.env` lines or raw
  command output at all.
- **Redact on write, and re-scan the whole store at session start/end; no "allow" marker.** Source: inversion of
  the baseline idea; push protection's block-at-the-boundary. Serves: secrets rule. Cost: S. Risk: over-redaction
  removes a useful hash; allowlist commit-hash provenance fields explicitly.
- **Validate dates strictly.** Source: Snyk (a wrongly formatted expiry "never expires"). Job: 2. Cost: S.
  Risk: none.

---

## Could not verify

- Y-statement author and year: Medium article returned HTTP 403; template text read from adr.github.io instead.
- Swimm storage internals (what is recorded per snippet, thresholds): vendor does not publish; the docs page
  `docs.swimm.io/features/keep-docs-updated/` returned 404. Only the vendor blog was read.
- Uber's Piranha blog post and PLDI 2024 paper: not opened; only the repository README was read.
- "Flag expiry dates enforced in CI" as a named product feature: no primary source found or opened.
- Rust `fixme` crate; the listed todo_or_die ports in other languages: existence not individually checked.
- The lead repo owner `parrrate/todo_by` does not exist (GitHub API 404); the actual repo is `parker-codes/todo_by`.
- `npm audit` native exception support: npmjs.com returned 403; only the better-npm-audit README was read.
- `semgrep/semgrep-docs` repo path guessed for the raw file returned 404; the rendered docs page was read instead.
  The `--disable-nosem` flag is not mentioned on that page.
- OPA core documentation (decision model outside Conftest/Gatekeeper): not opened.
- Kyverno: default value of `failureAction` not stated on the page read; using the TTL label to expire a
  PolicyException is not stated on either page.
- GitHub push protection per-push limits and delegated-bypass request expiry: not on the pages read.
- `pre-push` and `--no-verify`: the githooks page does not say.
- ESLint `eslint-suppressions.json` internal format: not described on the page read.
- Betterer deadlines: not on the introduction page.
- Kubernetes deprecation policy rules for CLI flags and the announcement requirement: page truncated before them.
- RFC "Obsoleted by" / "Updated by" reciprocal annotations: not defined in RFC 7322 section 4.1.4 as read.
- Renovate ignore-with-expiry: only keyword-scanned; no such option found; not read in full.
- Dependabot ignore expiry: none found in the pages read (the options reference was read only to character 100,000).
- "5 whys", a canonical runbook template, change-freeze calendars, robots.txt scoping, `.gitattributes` precedence,
  Mintlify drift bots, Optic, cram, git-blame-anchored doc references: not opened.
- Chesterton's fence, sunset provisions, poka-yoke, andon, checklists, rule of three: read on Wikipedia (secondary
  source), not in the original works.
- Several HTML pages were read through a summarising fetch tool that returns short quoted fragments; quotes above are
  those fragments and should be re-checked against the page before being reproduced verbatim in a hand-in document.
- Conftest licence: the LICENSE file header was read (Apache-style notice, "Copyright (C) 2019 Gareth Rushgrove");
  GitHub's API reports NOASSERTION. MADR: GitHub API reports NOASSERTION; the README states MIT OR CC0-1.0.
