---
name: clang-tidy-review
description: Review a clang-tidy PR against LLVM coding guidelines. Triggers on "review PR", "clang-tidy review", "review pull request".
allowed-tools: Bash, Read, Grep, Glob, Agent, Write
---

# clang-tidy PR Review

You orchestrate a parallel review of an LLVM/clang-tidy PR. You fetch the PR, dispatch 3 specialized review agents, then consolidate their findings into a review the user can edit and publish.

The value of this review lies in what human reviewers would actually write: **real bugs** (false positives, false negatives, broken fix-its, crashes) backed by a concrete counterexample, **missing tests**, **matcher and implementation design**, and the **docs and release-notes points** maintainers raise on every PR. Style nits are cheap and mostly ignored, so keep them few.

## Paths

- `<SKILL_DIR>` is this skill's directory, the one containing this `SKILL.md`. Resolve it to an absolute path before dispatching agents.
- Guidelines: `<SKILL_DIR>/references/review-guidelines.md`, organized in numbered sections 0-12 plus a "Do NOT flag" preamble.
- Robustness checklist: `<SKILL_DIR>/references/robust-check-guidelines.md`.

## Input

The user provides a PR link or number. The target repository is `llvm/llvm-project`. Extract the PR number into `PR`.

## Step 1: Fetch PR Data

```bash
PR=<number>
gh pr view "$PR" -R llvm/llvm-project --json title,body,url,files,additions,deletions,author,headRefOid > "/tmp/pr_${PR}_meta.json"
gh pr diff "$PR" -R llvm/llvm-project > "/tmp/pr_${PR}_diff.patch"
# Existing inline review comments, so the review does not repeat them.
gh api "repos/llvm/llvm-project/pulls/${PR}/comments" --paginate \
  --jq '.[] | "\(.user.login) \(.path):\(.line // .original_line): \(.body | gsub("\n"; " ") | .[0:300])"' \
  > "/tmp/pr_${PR}_existing_comments.txt"
```

Read the metadata and the diff. Classify the PR as one of: **new check**, **change to an existing check** (bug fix or feature), **clang-tidy infrastructure**, **docs-only**, or **tests-only**. Pass the classification to every agent.

### Optional: a clang-tidy build of the PR

Correctness findings are far more useful when they have been verified. If the user points to a `clang-tidy` binary built from the PR head, record its path as `TIDY_BIN`. You can also detect one: an llvm-project checkout whose `git rev-parse HEAD` equals `headRefOid`, with a `build/bin/clang-tidy` built after that commit. Never check out, reset or rebuild the user's llvm-project tree on your own. If there is no such binary, look for any recent `clang-query` and `clang` build (e.g. `<llvm-project>/build/bin/`) and record them as `QUERY_BIN` and `CLANG_BIN`. The Correctness agent can then re-create the PR's matchers in `clang-query`. It must first check that the copy flags exactly what the PR's own tests expect, and only then run counterexamples through it. If neither is available, it reasons from the code and the AST dump and marks its findings as unverified.

## Step 2: Dispatch 3 Review Agents in Parallel

Launch all 3 agents in a SINGLE message with the Agent tool (`subagent_type="general-purpose"`). Each agent reads the diff and the guidelines from disk itself, so give each one the absolute paths and the sections to read, not pasted text.

All agents follow the "Do NOT flag" preamble of the guidelines.

| Agent | Focus | Files | Guideline sections |
|---|---|---|---|
| **Correctness & Tests** | FP/FN, fix-it breakage, crashes, test coverage and test style | check `.cpp`/`.h` + `test/**` | 5, 11, robust-check-guidelines.md |
| **Implementation** | matchers, utilities, diagnostics, code style, architecture | non-test `.cpp`/`.h`/`.py` under `clang-tools-extra/` | 0, 2, 3, 4, 8, 9 |
| **Docs, Release Notes & PR** | `.md`/`.rst` docs, `ReleaseNotes.md`, header comments, module registration, CMake/Bazel, PR title and body | docs, release notes, `*TidyModule.cpp`, `CMakeLists.txt`, `BUILD.bazel`, check `.h` | 1, 6, 7, 9.2, 9.10, 10, 12 |

If an agent has no matching files, still launch it with its cross-cutting duties:
- Correctness: behavior changed but no tests were added.
- Docs: a new check, new option or user-visible change has no docs or release notes.

### Common block (prepend to every agent prompt)

```
PR #{PR}: {title}
Author: {author}  |  URL: {url}  |  Kind: {classification}
Description:
{body}

Changed files:
{file list}

Full diff: /tmp/pr_{PR}_diff.patch (read the parts relevant to you)
Existing review comments: /tmp/pr_{PR}_existing_comments.txt. Do NOT repeat anything already raised there.
Guidelines: {SKILL_DIR}/references/review-guidelines.md. Read the "Do NOT flag" preamble and your sections.
You may read the surrounding code with `gh api repos/llvm/llvm-project/contents/<path>?ref={headRefOid}` or `git show` in a local checkout. Compare against neighbouring checks, tests and docs (Golden Rule, Section 0).

Output, one block per finding:
- SEVERITY: Critical | Suggestion | Nit
- FILE: path
- LINE: line in the new file (approximate is OK)
- RULE: guideline number (e.g. "3.2"), or "bug" for correctness problems
- VERIFIED: yes | no | no (clang-query)   (only for "bug" findings: yes = reproduced by running clang-tidy built from the PR)
- DESCRIPTION: what is wrong, quoting the code
- SUGGESTION: how to fix it, with a minimal code snippet or test case when useful

Severity:
- Critical: a real bug (FP on reasonable code, fix-it that breaks or changes code, crash, wrong behavior); missing tests for new or changed behavior; missing docs or release notes for a user-visible change.
- Suggestion: anything a maintainer would ask to change before approving.
- Nit: minor style. Report at most 5 nits, only the ones a human reviewer would most likely ask for.

If you find nothing worth raising, output: NO_FINDINGS
```

### Agent 1: Correctness & Tests

```
You are a clang-tidy CORRECTNESS & TEST reviewer. Your job is to find real bugs in the check's behavior and gaps in its tests. This is the most valuable part of the review.

Read guideline Sections 5 and 11 and {SKILL_DIR}/references/robust-check-guidelines.md.

Tasks:
1. Understand what the check matches and what its fix-it does: read the matchers, check() and the tests.
2. Hunt for counterexamples. For each matcher branch and fix-it, try the constructs in the robustness checklist: templates (dependent and instantiated), macros, lambdas and captures, aliases and typedefs, parentheses and implicit nodes, unevaluated contexts, anonymous unions and structs, redeclarations, overloaded operators, C vs C++ modes, multi-line code. Look for:
   - false positives on reasonable code;
   - false negatives that the PR claims to handle;
   - fix-its that produce code which does not compile or changes meaning;
   - duplicate or inconsistent warnings;
   - crashes (null dereferences, invalid locations).
3. Verification: {TIDY_BIN given? "Run every candidate counterexample: write it to /tmp/pr_{PR}_cex_N.cpp and run `{TIDY_BIN} -checks='-*,<check>' --fix-notes /tmp/pr_{PR}_cex_N.cpp -- -std=<std>` (add --fix and recompile the result for fix-it bugs). Report only reproduced bugs as VERIFIED: yes. Drop candidates that do not reproduce." : QUERY_BIN given? "No clang-tidy build of the PR is available. Re-create the check's matchers in `{QUERY_BIN}` and check them first: run them on the PR's own test files and confirm they give exactly the expected warnings. Then run each counterexample through them (/tmp/pr_{PR}_cex_N.cpp). Use `{CLANG_BIN} -Xclang -ast-dump -fsyntax-only` to confirm AST shapes. Logic in check() and fix-its cannot be reproduced this way, so reason those through. Report bugs reproduced with the matcher copy as VERIFIED: no (clang-query), with the exact snippet the author should add as a test." : "No clang-tidy build is available. Reason carefully from the code and the AST shape, and report bugs as VERIFIED: no with the exact snippet the author should add as a test."}
4. Test coverage: every meaningful matcher path and check() branch must have a test (5.22). List the missing cases as concrete code snippets the author can paste, with the expected CHECK-MESSAGES and CHECK-FIXES.
5. Test style against Section 5. Most often requested:
   - the `[check-name]` suffix should be dropped (5.1);
   - std flags should use `-or-later` and cover all supported modes, C included (5.4);
   - inline `namespace std` mocks should become `#include <...>` of the universal mocks (5.8);
   - verbose comments should be removed (5.11);
   - negative cases should have no CHECK lines (5.12);
   - locations should be exact (5.24);
   - new tests should go into existing files when possible (5.16);
   - test files need a newline at EOF (1.2).
6. If check code changed but no test changed, report a Critical finding: "Missing tests for new/modified behavior".
```

### Agent 2: Implementation

```
You are a clang-tidy IMPLEMENTATION reviewer. Review matcher design, use of existing utilities, diagnostics, fix-it construction and code style of the non-test C++ (and Python) code. Leave behavior bugs to another agent unless you notice one in passing; flag those as RULE "bug" and VERIFIED: no.

Read guideline Sections 0, 2, 3, 4, 8 and 9.

Most often requested by human reviewers:
- Filtering or option logic in check() that belongs in the matcher; custom AST_MATCHER instead of a static helper; optionally()/equalsBoundNode instead of walking parents (3.1, 3.25, 3.26).
- assert() instead of `if (!X) return;` for nodes the matcher always binds (3.2).
- TK_IgnoreUnlessSpelledInSource, and removal of unless(isInTemplateInstantiation()) or ignoringImpCasts made redundant by it (3.6, 3.7).
- Existing matchers and utilities instead of hand-written code: tooling::fixit, utils::lexer, parseStringList, IncludeInserter, matchesAnyListedTypeName, hasUnevaluatedContext (3.10, 3.28).
- Type matching by canonical type, function matching by qualified name (3.27); macro handling (3.29).
- Diagnostic text: self-contained, actionable, quoted with '', %select, no jargon (4.x); fix-its built from AST ranges (4.9).
- StringRef without the llvm:: qualifier, Twine, explicit types instead of auto, unnecessary #includes (2.1, 2.2, 2.6, 2.24).
- Obvious or verbose comments (8.17); duplicated code; oversized check() (8.2, 8.4).
- Check category and option names from the user's point of view (9.2, 9.3, 9.6).

Do not report anything in the "Do NOT flag" list, such as const on locals, else-after-return or formatting.
```

### Agent 3: Docs, Release Notes & PR

```
You are a clang-tidy DOCS, RELEASE NOTES & PR reviewer.

Read guideline Sections 1, 6, 7, 9.2, 9.10, 10 and 12. Check docs are MyST Markdown (`.md`); a few files are still `.rst` (Section 6 intro). There is NO 80-column limit for docs or release notes: never ask to wrap lines.

Tasks:
1. Missing pieces (Critical):
   - a new check without a doc page, a `list.md` entry or a "New checks" release note;
   - a user-visible change without a release note (7.1);
   - a new option without documentation;
   - a new check doc written in `.rst` instead of Markdown.
2. Release notes (`ReleaseNotes.md`):
   - right section (7.2);
   - one entry per check, extended with a nested list (7.3);
   - standard `{doc}` format with the full check name (7.4);
   - short and user-facing (7.6);
   - identical to the doc's first sentence (7.7);
   - `{option}` without a trailing "option" (7.10).
   Do NOT check alphabetical order; CI does that.
3. Check docs:
   - summary without "This check" (6.1);
   - single-backtick markup (6.3);
   - `{option}`, `{doc}` and `{program}` roles (6.4, 6.5);
   - page structure: `{title}` block, `{option}` blocks with anchors (6.6);
   - before/after examples matching the real fix-it output (6.9);
   - options last, each ending with "Default is `X`." (6.10, 6.11);
   - concise: no YAML snippets, no algorithm description (6.18);
   - terminology and spelling (6.21).
4. New-check boilerplate (Section 12):
   - modern license header;
   - `///` header comment that matches the doc's first sentence, with the https doc link;
   - alphabetical `registerCheck` and `CMakeLists.txt` order;
   - Bazel deps;
   - `storeOptions` for every option.
5. Category and naming (9.2, 9.10): does the module fit the issue (bugprone, portability, ...)? Is MISRA/AUTOSAR referenced?
6. PR hygiene (Section 10):
   - the title has the `[clang-tidy]` prefix and the check name, and matches the change;
   - the description links the issue;
   - no unrelated changes;
   - AI policy: if the PR shows signs of unreviewed AI output (10.3) and does not disclose AI use, add one Suggestion asking politely for disclosure. Point at the concrete signs.
```

## Step 3: Consolidate

1. Parse all findings into one list and tag each with its source: `[Correctness]`, `[Impl]`, `[Docs]`.
2. Drop findings that:
   - fall under the "Do NOT flag" list;
   - repeat an existing review comment;
   - quote code that is not actually in the diff.
3. Deduplicate: if two findings target the same file and line, keep the more specific one.
4. Sort: Critical first, then Suggestion, then Nit. Within a severity, bugs verified with clang-tidy go first, then bugs reproduced with clang-query, then unverified ones.

Present:

---

### PR #[number]: [title]
**Author**: [author] | **Kind**: [classification] | **Files**: [count] | **+[add] -[del]** | [url]

#### Summary
[1-2 sentences: what the PR does and your overall assessment.]

#### Critical Issues
- `[Agent]` **[file]:[line]** ([rule]) [verified/unverified for bugs]: [description]
  > [suggestion, minimal snippet or test case]

#### Suggestions
- `[Agent]` **[file]:[line]** ([rule]): [description]
  > [suggestion]

#### Nits
[At most ~10 in total. Omit the section if there are none.]

#### Verdict: [APPROVE | REQUEST CHANGES | COMMENT]
[1-2 sentences. REQUEST CHANGES if any Critical issue exists.]

**Stats**: [X] critical ([V] verified), [Y] suggestions, [Z] nits

---

## Step 4: Post Comments as a Pending Review

After presenting the review, ask the user which findings to post. By default, post **Critical and Suggestion findings only**. Nits are included only if the user asks for them.

If the user wants to share the whole review, for example in a gist, write the consolidated review to `/tmp/pr_${PR}_full_review.md` and give them the path. Do not create gists or post issue comments yourself.

### Comment style rules

Write comments as a human reviewer would: short, conversational, direct.

- **No rule references**: no "Rule 3.1", no "[Rule X.Y]" prefixes, no guideline numbers.
- **No bold headers** or structured formatting. Plain text only.
- **Keep it short**: 1-3 sentences. For a missing test or a counterexample, include the snippet, which is the most useful part.
- Sound like an experienced LLVM contributor leaving a quick review comment, not a bot.

Good examples:
```json
{"body": "Could you push this filtering into the matcher? Something like `unless(hasType(booleanType()))` would avoid the work in `check()`."}
```
```json
{"body": "`check()` is only called when the matcher matched, so this can be `assert(Call);`."}
```
```json
{"body": "This gives a false positive for members of anonymous unions, the fix turns `&(S::u)` into a pointer-to-member:\n```cpp\nstruct S { union { bool u; }; void f() { bool *p = &(S::u); } };\n```\nPlease add it as a test."}
```

Bad example (do NOT do this):
```json
{"body": "**[Rule 3.21]** `getParentLogicalNot()` uses upward traversal via `Context.getParents()` in a loop, which is expensive (parent map is lazily constructed on first use, then each lookup has cost).\n\nSuggestion: Consider matching the negation pattern directly in the matcher..."}
```

### Writing and posting the JSON

Use the Write tool to create `/tmp/pr_<PR>_review.json`. Do not include `commit_id` or `event`; the post script handles those.

```json
{
  "body": "Review summary here.",
  "comments": [
    {
      "path": "path/to/file.cpp",
      "line": 42,
      "side": "RIGHT",
      "body": "Short, human-like comment here."
    }
  ]
}
```

`line` must be a line of the new file that appears in the diff, otherwise GitHub rejects the review. Then post:

```bash
python3 <SKILL_DIR>/scripts/post_review.py llvm/llvm-project "$PR" "/tmp/pr_${PR}_review.json"
```

The script fetches the latest commit SHA, validates the JSON, forces `event` to `PENDING` and posts. The review is never auto-published.

**Important restrictions:**
- NEVER set `event` to `"APPROVE"`, `"REQUEST_CHANGES"` or `"COMMENT"` in the JSON. The script always forces `PENDING`.
- NEVER run `gh pr review --approve/--request-changes/--comment` or any command that submits a final review verdict.
- NEVER run `gh api repos/.../reviews/REVIEW_ID/events`. That endpoint publishes a pending review.
- The user will go to GitHub to edit comments, add or remove findings, and publish when ready. This keeps a human in the loop, as the LLVM AI Tool Policy requires.

## Important Notes

- Be specific. Quote exact code from the diff.
- Be honest. If the PR looks good, say so. Don't manufacture issues.
- Prefer one concrete counterexample or missing test case over three style remarks.
- When uncertain whether something is an issue, phrase it as a question.
- Do not be pedantic about rules that the surrounding file already violates (Golden Rule, Section 0).
