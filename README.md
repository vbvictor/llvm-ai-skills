# llvm-ai-skills

Five [Agent Skills](https://agentskills.io/specification) for working on clang-tidy in [llvm-project](https://github.com/llvm/llvm-project). Codex and Claude Code read the same instructions, references and scripts from [skills/](skills/).

## Install

Run this from the directory where you cloned this repository to make the skills available in your LLVM checkout and other projects.

```bash
./install_skills.sh
```

The installer creates one symlink per skill for each client. You can run it again after adding a skill. Existing links to this checkout keep working, including links through the old `.claude/skills/` path. The installer stops if a name belongs to another file or link.

| Client | Personal installation | Project installation | Example prompt |
| --- | --- | --- | --- |
| [Codex CLI or IDE](https://developers.openai.com/codex/skills/) | `~/.agents/skills/` | `.agents/skills/` | `$clang-tidy-review 123456` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/` | `.claude/skills/` | `/clang-tidy-review 123456` |

Replace `123456` with an LLVM pull request number or URL. Start a new session if the skill list is stale.

If you used the old names, `triage-clang-tidy-fp` is now `clang-tidy-triage-fp`, `fix-clang-tidy-fp` is `clang-tidy-fix-false-positives` and `batch-fix-clang-tidy-fp` is `clang-tidy-batch-fix`.

For just one client, run `./install_skills.sh --codex` or `./install_skills.sh --claude`.
To limit installation to a single checkout, use `./install_skills.sh --project /path/to/llvm-project`. You can combine this with either client flag. Choose one scope to avoid duplicate entries. Project links contain absolute paths and can appear as untracked files. Prefer personal installation for batch fixes, which require a clean working tree.

## Choose a skill

| Skill | What it does |
| --- | --- |
| [clang-tidy-review](skills/clang-tidy-review/SKILL.md) | Review a pull request. Create a pending GitHub review only after approval. |
| [clang-tidy-fp-finder](skills/clang-tidy-fp-finder/SKILL.md) | Probe a named check with local reproducers and report confirmed bugs. |
| [clang-tidy-triage-fp](skills/clang-tidy-triage-fp/SKILL.md) | Analyze open false-positive issues and write a triage report. |
| [clang-tidy-fix-false-positives](skills/clang-tidy-fix-false-positives/SKILL.md) | Write tests and fix one selected issue. Leave changes uncommitted. |
| [clang-tidy-batch-fix](skills/clang-tidy-batch-fix/SKILL.md) | Work through a confirmed triage report and commit each successful fix on its own local branch. |

The installer needs Bash and symlink support. For GitHub access, authenticate `gh`. The helper scripts use Python 3. Run source-based workflows from an LLVM checkout. Local testing needs a suitable LLVM build, and the finder uses `build/bin/clang-tidy`. Each client applies its own tool permissions. All workflows can run in a single session without subagents.

## Layout

Edit [skills/](skills/) directly. The `.agents/skills` and `.claude/skills` links here let both clients discover the skills in this repository. Use the installer above to access them from a separate LLVM checkout.

For manual installation, link each `skills/<name>/` directory into the client directory in the table. If you copy files instead, copy the contents of `skills/` including `_shared/`. Four skills use its scripts or references. Keep this checkout in place while using symlinks.
