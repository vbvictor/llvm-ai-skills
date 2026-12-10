# Code Review Guidelines

Extracted from real review comments on LLVM/clang-tidy PRs (last refreshed against the PR history of March to December 2026), the [LLVM Coding Standards](https://llvm.org/docs/CodingStandards.html) and the [clang-tidy Contributing guide](https://clang.llvm.org/extra/clang-tidy/Contributing.html).

**References**:
- [LLVM Programmer's Manual](https://llvm.org/docs/ProgrammersManual.html)
- [LLVM Coding Standards](https://llvm.org/docs/CodingStandards.html)
- [LLVM AI Tool Policy](https://llvm.org/docs/AIToolPolicy.html)

---

## Do NOT flag

CI or tooling already reports these, or they cannot be judged from the diff. Reporting them only adds noise.

- **C++ and Python formatting of non-test code.** The `code-format` CI job runs `git clang-format` and `darker` on changed lines. That covers source line width, indentation, spaces before parentheses, namespace indentation, lambda formatting and tabs. Test files are the exception: `clang-tools-extra/test/.clang-format` has `DisableFormat: true`, so badly formatted tests ("please fix formatting in this test file") are still a valid review comment.
- **Rules that the CI clang-tidy job already enforces.** The `pr-code-lint` job runs clang-tidy on `clang-tools-extra/clang-tidy/**` with the repository `.clang-tidy`. It covers:
  - `const` on local variables (`misc-const-correctness`);
  - identifier case (`readability-identifier-naming`);
  - include order (`llvm-include-order`);
  - header guards (`llvm-header-guard`);
  - `else` after `return` (`llvm-else-after-return`);
  - `static` instead of an anonymous namespace for functions and variables (`llvm-prefer-static-over-anonymous-namespace`);
  - redundant `cast<>` (`llvm-redundant-casting`);
  - `llvm::find`/`llvm::any_of`/... range wrappers instead of `begin()`/`end()` (`llvm-use-ranges`);
  - redundant `inline` (`readability-redundant-inline-specifier`);
  - `std::endl` (`performance-avoid-endl`);
  - conversion to range-based `for` (`modernize-loop-convert`);
  - accidental copies in range-`for` (`performance-for-range-copy`);
  - `auto *` qualification (`llvm-qualified-auto`).
- **Order of Release Notes entries and `list.md`.** `check_alphabetical_order.py` and lit tests check it. This does not cover `registerCheck` order or `CMakeLists.txt` order; see 12.4.
- **Documentation line length.** There is no 80-column limit for documentation any more (the [RFC](https://discourse.llvm.org/t/rfc-remove-80-column-limit-in-documentation-files/89678) was accepted in May 2026). Do not ask to wrap or reflow doc or release-note text.
- **Process outside the diff:** number of approvals, waiting for other reviewers, rebasing, CI status, email visibility, resolving conversations.

---

## 0. The Golden Rule

**If you are extending, enhancing, or bug fixing already implemented code, use the style that is already being used so that the source is uniform and easy to follow.** Refer to typical files in the repo when reviewing code. New tests, docs and release notes should look like their neighbours.

---

## 1. Whitespace & Characters (files clang-format does not cover)

### 1.1 No trailing whitespace
Applies to docs, release notes, test `CHECK` lines, Python and CMake files.

### 1.2 Newline at EOF
This is frequently requested for new test files, mock headers and docs.

### 1.3 ASCII only
Do not use em-dashes, smart quotes, arrows or other non-ASCII characters in code, comments, tests or docs. Do not write comments in ALL CAPS or in languages other than English.

---

## 2. Code Style & Conventions

### 2.1 Use `StringRef` over `const char *` or `std::string`
Prefer `StringRef` for non-owning string parameters, members and return types. Avoid unnecessary `std::string` allocations when ownership is not needed. In clang-tidy code, write `StringRef`, `SmallVector`, `ArrayRef` and similar types without the `llvm::` qualifier, because `clang/Basic/LLVM.h` already brings them into scope.

### 2.2 Use `llvm::Twine` for string concatenation
When building strings by concatenation, use `(llvm::Twine(A) + B + C).str()` instead of `std::string` with `+`.

### 2.3 Prefer early return to reduce nesting and diff size
Instead of wrapping large code blocks inside an `if` body, use an early return with the negated condition.

### 2.4 Combine conditions
Use C++17 `if` init-statements (`if (const auto *X = ...; X && ...)`) to avoid nested `if`s and reduce scope. Merge nested `if`s with no `else` into one condition.

### 2.5 No braces for single-statement if/else/loop bodies
Following the LLVM Coding Standards, single-statement bodies should not have curly braces. Also flag a `{ }` scope that has no purpose.

### 2.6 Use `auto` only when the type is spelled on the same line
Spell out the type (`const CXXRecordDecl *RD = ...`) unless it is already visible from a cast, `getNodeAs<T>`, `dyn_cast<T>`, a constructor or `make_*`. Reviewers request this often.

### 2.7 Use `!` instead of `not`

### 2.8 Prefer `isInvalid()` over `!isValid()`
Use the positive predicate form to avoid double negation.

### 2.9 Anonymous namespaces only for classes and matchers
Only class declarations and `AST_MATCHER` definitions go in anonymous namespaces. If a file has several anonymous namespaces, consolidate them into one.

### 2.10 Use `std::next` over iterator arithmetic

### 2.11 Use conventional iterator names
Name iterators `It`, `I`/`E` and similar.

### 2.12 Return boolean expressions directly
Write `return expression;` instead of `if (...) return true; else return false;`.

### 2.13 Prefer `return` over `break` in switch statements
When the function should exit after a case, use `return`.

### 2.14 Use positive boolean variable names
Avoid double negation. Prefer `PossiblyFunctionLike` over `PossiblyNotFunctionLike`.

### 2.15 Prefer LLVM container types
Use LLVM containers over standard library equivalents:
- **Sequences**: `ArrayRef`, `TinyPtrVector`, `SmallVector` over `std::vector`/`std::list`. Never use `<list>`. Avoid `std::vector<bool>`. Use `SmallVector<T>` without an explicit inline size unless there is a measured reason.
- **Sets**: `SmallSet`, `SmallPtrSet`, `StringSet`, `DenseSet` over `<set>`.
- **Maps**: `StringMap`, `IndexedMap`, `DenseMap` over `<map>`, `std::multimap` and `std::unordered_map`.

### 2.16 Use `static constexpr llvm::StringLiteral` for string constants
Prefer it over `const char *`.

### 2.17 Declare variables close to their first use

### 2.18 Put early-return checks before variable declarations
Avoid declaring variables that are unused on the early-exit path.

### 2.19 Avoid reserved identifiers in test code
Don't use identifiers with leading underscores or other reserved patterns.

### 2.20 Use `dyn_cast_if_present` for null-safe casts
When the input pointer might be null, `dyn_cast_if_present` can also fold a separate null check into the cast.

### 2.21 Comments: `//` for normal, `///` for doxygen
In C code, keep comments C89-compatible.

### 2.22 No RTTI or exceptions
`dynamic_cast<>` is not allowed. Use LLVM's `isa<>`, `cast<>` and `dyn_cast<>`.

### 2.23 Use the same `struct`/`class` keyword everywhere
All declarations and definitions of a type must use the same keyword. Use `struct` when all members are public.

### 2.24 Minimize `#include`s
Do not add includes that are not needed. clang-tidy code relies on transitive includes from `ClangTidyCheck.h` and `ASTMatchFinder.h`, so new includes such as `clang/AST/Type.h`, `clang/Basic/LLVM.h` and `<vector>` are usually unnecessary. Reviewers ask for this often. Use forward declarations where possible.

### 2.25 Use `continue` to simplify loops

### 2.26 Turn predicate loops into predicate functions
Extract complex loop conditions into named predicate functions, or use `llvm::any_of`/`llvm::count_if`/`llvm::equal`.

### 2.27 No static constructors

### 2.28 Don't use braced initializer lists to call a constructor

### 2.29 `using namespace std` is forbidden

### 2.30 `#include <iostream>` is forbidden

### 2.31 Use `llvm_unreachable` for impossible code paths
Use it instead of `assert(false)`, and instead of an artificial `Unknown` enumerator with a dead branch.

### 2.32 Use `llvm::Error` over exceptions and `std::error_code`

### 2.33 No `default` label in exhaustive enum switches
Omit `default:` in fully covered switches over enumerations to keep `-Wswitch` warnings.

### 2.34 Use preincrement (`++X`)

### 2.35 Use `llvm::sort` over `std::sort`
`llvm::sort` catches non-determinism with `-DEXPENSIVE_CHECKS`.

### 2.36 Use `raw_ostream`, not `ostream`

### 2.37 Don't re-evaluate `end()` in loops
Cache `end()` when the container isn't mutated, in loops that cannot be range-based.

### 2.38 Self-contained headers
Header files should compile on their own and end in `.h`. Non-header includes should end in `.inc`.

### 2.39 Virtual method anchor
If a class has a vtable and is defined in a header, it must have at least one out-of-line virtual method.

### 2.40 Don't put internal interfaces in public headers

### 2.41 Restrict visibility
Functions and variables should have the most restricted visibility possible.

### 2.42 Use structured bindings
Prefer `const auto [Key, Value] = ...` over `.first`/`.second` when it reads better.

### 2.43 Pass only what is needed
Helpers should take `const SourceManager &` or `const ASTContext &` instead of the whole `MatchResult`.

---

## 3. AST Matchers & Check Design

### 3.1 Push filtering and option logic into matchers, not `check()`
When possible, express filtering in the AST matcher rather than doing it imperatively in the `check()` callback. This is the most common implementation comment. It makes the check more declarative, avoids unnecessary callback invocations and often improves performance.
```cpp
// Don't do this:
check() {
  if (Function->isVariadic())
    return;
}
// Use this:
addMatcher(... functionDecl(unless(isVariadic())))
// Options too:
addMatcher(... IgnoreOverloads ? functionDecl(unless(isOverloaded())) : functionDecl())
```
If no existing matcher fits, write a custom `AST_MATCHER`; see 3.25.

### 3.2 Use `assert()` for expected matcher results
`check()` runs only when the matcher matched, so a node that is always bound must be asserted, not checked with `if (!X) return;`. Use an `if` only for nodes bound inside `optionally()`/`anyOf()`.

### 3.3 Use `assert` liberally for invariants

### 3.4 Do not duplicate error handling with both `assert` and `if`
Use either `assert` (for invariants) or `if` (for runtime handling), not both. Also flag null checks on pointers that cannot be null.

### 3.5 Override `getCheckTraversalKind()` instead of explicit `traverse()` calls
When a check needs a specific traversal kind, override the method rather than wrapping matchers.

### 3.6 Use `TK_IgnoreUnlessSpelledInSource` for non-template checks
When a check doesn't need template instantiations or implicit code, override `getCheckTraversalKind()` to return `TK_IgnoreUnlessSpelledInSource`. This can also speed up checks significantly, especially when matching popular nodes like `IfStmt` or `binaryOperator`. You can switch the traversal kind for part of a matcher when needed.

### 3.7 Use `unless(isInTemplateInstantiation())` to avoid duplicate warnings
This is redundant, and should be removed, when the check already uses `TK_IgnoreUnlessSpelledInSource`. The same goes for `ignoringImpCasts`/`ignoringImplicit` wrappers that the traversal kind makes unnecessary.

### 3.8 Use `unless(isExpansionInSystemHeader())` to ignore system headers

### 3.9 Be cautious with `TK_AsIs`
It may cause false positives on template specializations where only some instantiations match.

### 3.10 Use existing specific matchers over manual filtering
Check the [AST Matcher Reference](https://clang.llvm.org/docs/LibASTMatchersReference.html) before writing code. Examples: `cxxConversionDecl`, `hasAnyName`, `argumentCountIs`, `argumentCountAtLeast`, `templateArgumentCountIs`, `hasTemplateArgument`, `explicitCastExpr`, `hasTypeLoc`, `arrayTypeLoc`, `isNoReturn`.

### 3.11 Use `has` instead of `hasDescendant` when only direct children matter

### 3.12 Order matcher predicates by cost
Narrowing matchers like `isVariadic()`, `hasName()` and `isConst()` are cheap. Traversal matchers like `has`, `hasDescendant` and `forEach`, and regex name matchers, are expensive. Put the cheap ones first so the match can exit early.

### 3.13 Use distinct binding names for different matchers

### 3.14 Factor out common sub-expressions
If every entry in `anyOf` has the same wrapper, move it outside. Use `mapAnyOf(declRefExpr, memberExpr).with(...)` for the same constraint on several node kinds.

### 3.15 Move reusable matchers to shared locations
If a locally defined matcher could be useful to other checks, move it to `utils/Matchers.h` or the main matcher library.

### 3.16 Override `isLanguageVersionSupported` for language-specific checks
Don't silently do nothing. The supported languages must match reality, including C where it applies (for example, C23 has `constexpr`), and must match the tests (5.4).

### 3.17 Wrap ternary matcher branches for type compatibility
Both branches must have compatible types. Wrap with `stmt()` or similar.

### 3.18 Be cautious with static locals in matchers

### 3.19 Avoid unnecessary lambdas
If a lambda just wraps a direct expression, assign the expression directly.

### 3.20 Prefer traversing down, not up
`hasParent` and `hasAncestor` are expensive: the first upward traversal builds a parent map for the whole AST, and every lookup goes through it. The same applies to `getParents()` loops in `check()`. Anchor the matcher at the outermost node you care about and traverse down to the target.

### 3.21 Efficient upward traversal through DeclContext
Upward traversal is cheap from a node that has a `DeclContext` to another `DeclContext` (for example with `hasDeclContext`).

### 3.22 Prefer `anyOf(...)` over multiple `addMatcher()` calls
```cpp
// Prefer:
Finder->addMatcher(binaryOperator(hasAnyOperatorName("!=", "==")));
// Instead of:
Finder->addMatcher(binaryOperator(hasOperatorName("!=")));
Finder->addMatcher(binaryOperator(hasOperatorName("==")));
```

### 3.23 Template code: instantiated vs. uninstantiated matching
Matching against instantiated templates is easier when you need type information, but produces many extra AST nodes (implicit conversions, `MaterializeTemporaryExpr` and so on). Uninstantiated code has dependent names, unresolved lookup expressions and `ElaboratedType` nodes.

### 3.24 Transformers and `applyFirst` with `forEachXXX` matchers
`TransformerClangTidyCheck` and `applyFirst` are tricky when combined with `forEachXXX` matchers.

### 3.25 Put custom `AST_MATCHER`s in an anonymous namespace inside `namespace clang::tidy::<module>`
Then there is no need for `clang::` or `ast_matchers::` qualifiers. A custom matcher is preferred over a `static` helper that is called from `check()`.

### 3.26 Bind optional nodes instead of searching for them in `check()`
Use `optionally(expr(...).bind("x"))`, and `equalsBoundNode` to relate nodes, instead of walking parents or children in `check()`.

### 3.27 Match by semantics, not spelling
Match types with `hasType(hasCanonicalType(...))` or `hasUnqualifiedDesugaredType`, not by name: matching `int` by name misses typedefs, aliases and `short`. Match functions by fully qualified name (`::std::isalpha`) so that `custom::isalpha` and member functions do not match.

### 3.28 Reuse existing utilities
Prefer existing helpers to hand-written lexing and string building:
- `clang/Tooling/FixIt.h`: `tooling::fixit::createReplacement`, `createRemoval`, `getText`.
- `utils::lexer`: `findNextTokenSkippingComments`, `findNextAnyTokenKind`, and similar.
- `utils::options::parseStringList` and `serializeStringList` for list options.
- `utils::IncludeInserter` for adding `#include`s from fix-its.
- `matchers::matchesAnyListedTypeName`, `matchesAnyListedRegexName` and `hasUnevaluatedContext` from `utils/Matchers.h`.
- `utils::decl_ref_expr::allDeclRefExprs`.
- AST helpers such as `Stmt::stripLabelLikeStatements`, `Expr::IgnoreParenImpCasts` and the AST's own locations (`getLParenLoc`, `TypeLoc` ranges). Use these instead of re-lexing.

### 3.29 Handle macros explicitly
Check `isMacroID()` on both the begin and end locations. Don't emit fix-its that rewrite macro bodies or arguments unless the fix is safe for every expansion. Consider an `IgnoreMacros` option.

### 3.30 Exclude unevaluated contexts where relevant
Code inside `decltype`, `sizeof`, `noexcept` and `requires` is not executed. Check whether the check should warn there.

---

## 4. Diagnostics & Fix-its

### 4.1 Messages are lowercase, with no trailing period

### 4.2 Messages are self-contained and actionable
The user should understand what is wrong and what to write instead without reading the docs. Avoid jargon and vague words: reviewers objected to "idiom" and "unsound". Explain *why* something is problematic.

### 4.3 Use note diagnostics for per-item details
Keep the main warning concise and emit individual items as separate notes. Don't emit two warnings for one problem.

### 4.4 Include enough context
Name the relevant identifiers and values. Don't interpolate whole source expressions into the message; highlight them with a source range instead.

### 4.5 Quote code in messages with single quotes
Write `'%0'`, `'const'` and `'std::has_one_bit'`, not backticks or bare names.

### 4.6 Use `%0`/`%1` placeholders and `%select{...}`
Follow clang diagnostic conventions. Don't build messages by string concatenation or duplicate `diag()` calls that differ in one word.

### 4.7 Always emit diagnostics, even when fix-its are unavailable

### 4.8 Do not create fix-its that break code
If a transformation would break some usages, either fix all affected locations, attach the fix to a note, or omit it.

### 4.9 Build fix-its from AST ranges
Remove or replace the source range of the expression or statement instead of computing character offsets. Don't insert formatting whitespace, which is clang-format's job. Don't hard-code `\n`: use the file's newline style (`SourceManager::getBufferData(FID).detectEOL()`).

---

## 5. Testing Requirements

### 5.1 Match full diagnostic messages in tests
The first occurrence of each unique diagnostic in a test file must spell out the full warning text, without `{{.*}}` wildcards. Later occurrences may be truncated if the text exceeds 120 characters. When only one check runs, omit the `[check-name]` suffix. Including it is a common sign of AI-written tests.

### 5.2 Add both positive and negative tests

### 5.3 Add comprehensive edge-case tests
Cover the following, plus other constructs that could cause false positives or bad fixes:
- templates (instantiation, specialization, dependent code);
- macros;
- lambdas (captures, nesting);
- type aliases and typedefs;
- parenthesized expressions;
- unevaluated contexts (`decltype`, `sizeof`);
- anonymous unions and structs;
- redeclarations and out-of-line definitions;
- forward declarations;
- overloaded operators;
- multi-line and differently formatted code.

### 5.4 Use the `-or-later` suffix and cover every supported language mode
Use `-std=c++17-or-later` instead of `-std=c++17`. The tests must match the check's `isLanguageVersionSupported()`: if the check only requires `LangOpts.CPlusPlus`, use `-std=c++98-or-later`, and if it supports C, add C tests (for example `-std=c99-or-later`). `-or-earlier` is also available, for example `-std=c17-or-earlier`. Without `-std`, `check_clang_tidy.py` defaults to `c++11-or-later` for C++ and `c99-or-later` for C.

### 5.5 Do not increase the minimum language standard in existing tests
Create a new test file, or guard the new code with `#if __cplusplus`, instead of bumping the existing standard.

### 5.6 Use the correct standard for the features being tested

### 5.7 Separate files or suffixes when behavior differs by standard
Use separate files (for example `check.cpp` and `check-cxx20.cpp`) or `-check-suffixes` in one file.

### 5.8 Use the universal std mock headers
`%check_clang_tidy` already passes `-isystem .../Inputs/Headers/std`, so write `#include <vector>`, `<string>`, `<utility>` and so on, with no extra `-isystem` and no inline `namespace std { ... }` mocks. If a declaration is missing, add it to the right mock header under `test/clang-tidy/checkers/Inputs/Headers/std/`, in the header the standard puts it in.

### 5.9 Tests should not depend on real system headers

### 5.10 Tests should not depend on the platform
Avoid shell tools that may not exist everywhere. Types like `__int128` need an explicit `--target`.

### 5.11 No explanatory comments in tests unless something is non-obvious
Remove comments such as `// Should NOT trigger`, `// no-warning`, `// Case 1: ...` and `// ===== POSITIVE CASES =====` banners. Reviewers ask for this often; it is also a common sign of AI-written tests.

### 5.12 Negative cases need no CHECK lines
Unmatched diagnostics already fail the test. Don't write `CHECK-MESSAGES-NOT` or `CHECK-FIXES-NOT`, and don't write `CHECK-FIXES` for code that is not changed.

### 5.13 Add CHECK-FIXES alongside CHECK-MESSAGES when fix-its exist
When a test case intentionally has no fix-it, omit CHECK-FIXES without an explanatory comment. For fixes that delete code, also check that the surrounding code is preserved.

### 5.14 Test diagnostic notes, not just warnings
Use `CHECK-NOTES` when the check emits notes.

### 5.15 Split long RUN lines
Use line continuation (`\`) for long `-config` options.

### 5.16 Add tests to existing test files when possible
Prefer extending an existing file, or adding a RUN line to it, over creating a new file such as `check-gh12345.cpp`.

### 5.17 Give test entities meaningful names
Use names like `Base`/`Derived` or `Person`, not `a1` or `weird_case`.

### 5.18 Avoid built-ins in test code
Use standard constructs when possible.

### 5.19 Don't add `GH-XXXX` namespaces to small test files
`git blame` serves that purpose.

### 5.20 Keep false-positive tests for regression detection
Keep known FP cases, marked with FIXME, so that refactoring patches notice accidental fixes.

### 5.21 Run new checks on real codebases
For new checks and large behavior changes, ask whether the author ran the check on LLVM or other real projects and whether the fixed code still compiles.

### 5.22 Test every meaningful matcher path
Every condition in a matcher or in `check()` needs a test. If a path cannot be covered by any test, it is probably dead and should be removed.

### 5.23 Place test files in the correct directory

### 5.24 Use exact locations
Write `[[@LINE-1]]:13`, not a `{{[0-9]+}}` column, and put the CHECK line right after the code it refers to.

### 5.25 No `{{^}}`/`{{$}}` anchors in CHECK-FIXES
`CHECK-FIXES` lines are matched as full lines (`--match-full-lines`).

### 5.26 Use `%check_clang_tidy`
Don't use raw `clang-tidy ... | FileCheck` RUN lines unless needed. Don't pass flags that the script already adds, and don't leave a bare `--` when no extra arguments follow.

### 5.27 Format test code by hand
clang-format is disabled for `clang-tools-extra/test/`, so CI won't catch problems there. Test code should still follow LLVM style: consistent 2-space indentation and one declaration per line. The test cases should come first in the file: put helper declarations at the top only if they are needed, and move long helper bodies to the bottom. Don't scatter test cases between helper class declarations. Keep blank lines in the same place as before, so the diff stays minimal.

---

## 6. Documentation Standards

Check docs live in `clang-tools-extra/docs/clang-tidy/checks/<module>/<check>.md` and are written in **MyST Markdown**. A few pages are still `.rst`, for example `Contributing.rst`, `index.rst` and some check docs. New check docs must be Markdown. When a PR substantially edits an `.rst` check doc, reviewers ask to convert it; the conversion PRs (#210467, #232207) are examples.

### 6.1 Omit "This check" in summaries
Start directly with what the check does: "Finds uses of..." not "This check finds...".

### 6.2 Make the first sentence its own paragraph
The summary sentence is the one reused in the release notes and the header comment (7.7).

### 6.3 Code markup
- **Markdown**: single backticks for everything, including language constructs, option names and option values (`` `std::move` ``, `` `true` ``, `` `::std::vector` ``).
- **RST** (remaining files): double backticks for language constructs and single backticks for option names and values.

### 6.4 Refer to options with roles
In Markdown use `` {option}`OptionName` `` or a link to the option anchor (`` [`OptionName`](#check-name-option-name) ``). Don't add the word "option" after `{option}`. In RST use `` :option:`OptionName` ``.

### 6.5 Cross-references
Use `` {doc}`bugprone-foo <../bugprone/foo>` `` for other checks, not `.html` links. Use `` {program}`clang-tidy` `` and `` {program}`clangd` `` for tools.

### 6.6 Page structure
A Markdown check doc starts with a ` ```{title} clang-tidy - <check-name> ``` ` block, then `# <check-name>`. Sections use `## Options`, `## Limitations` and so on. Options are ` ```{option} Name ` blocks, using four backticks when the block contains a code example, each preceded by an `(check-name-option-name)=` anchor. Code blocks carry a language tag (` ```c++ `). In RST, heading underlines must have the same length as the title. Follow neighbouring docs (for example `readability/ambiguous-smartptr-reset-call.md`).

### 6.7 Document known limitations in a "Limitations" section
Only list cases the check could handle but does not. Cases that are impossible to handle do not belong there.

### 6.8 Document what to use instead
When flagging a pattern, explain the recommended alternative.

### 6.9 Provide before/after code examples
The "after" examples should show the actual fix-it output from the check, not hand-written idealized code.

### 6.10 The options section comes last

### 6.11 End option descriptions with the default
The last sentence is "Default is `X`.", with exactly that wording. For empty values write "Default is empty string." Use `true`/`false` for booleans. Don't write "Default:" or "By default it is ...", and don't put the default in the middle of a long description.

### 6.12 Document built-in defaults before options
When a check has built-in default lists, document them prominently.

### 6.13 Document regex support explicitly

### 6.14 Document how to suppress diagnostics

### 6.15 Don't remove existing documentation when redirecting checks
Preserve content when creating aliases, and note differences in option defaults.

### 6.16 Keep CERT/standard reference links in alias docs

### 6.17 Put detailed documentation in docs, not header comments
Headers keep only a brief summary (12.3). Behaviour notes found in code comments, such as "overloaded functions are skipped", belong in the docs.

### 6.18 Keep documentation concise
Avoid:
- YAML examples for individual options;
- sentences like "This check offers no automated fix";
- descriptions of the check's algorithm or implementation;
- speculative claims like "optimizes branch prediction";
- repeating something the first paragraph already says.

Overly verbose docs are a common sign of AI-written text. Use 2-space indentation in code examples.

### 6.19 One construct per line in nested code examples

### 6.20 Add hyperlinks for external tools and standards

### 6.21 Grammar, spelling and terminology
Proofread the text. Use "check", not "checker"; "fix-it"; "Boolean" (capitalized); "bit field"; "De Morgan's". Use user-facing names, not internal LLVM types such as `llvm::SmallVector` or `Stmt::Profile`.

### 6.22 Use consistent terminology
Don't alternate between qualified and unqualified forms, or between "definition" and "declaration", arbitrarily.

### 6.23 Write comments as English prose
Use proper capitalization, punctuation and complete sentences. Describe *what* and *why*, not *how* at a micro level.

### 6.24 Document non-trivial classes with doxygen
Every non-trivial class should have a `///` doxygen comment block.

### 6.25 Use doxygen parameter conventions
Use `\p name` to refer to parameters in prose, `\param name` to document them, `\returns` for return values and `\code ... \endcode` for examples.

### 6.26 Every source file needs a header
Use the modern header: `//===----------------------------------------------------------------------===//` followed by the license lines. Don't put the filename or the `-*- C++ -*-` mode line in the first line. Reviewers ask for this on most new checks.

### 6.27 Use `#if 0` for commented-out code
Don't disable code blocks with C-style `/* */` comments.

### 6.28 Don't rewrap text
In Markdown, lines don't need wrapping. Don't reflow unchanged text, because it creates diff noise and merge conflicts.

---

## 7. Release Notes

Release notes live in `clang-tools-extra/docs/ReleaseNotes.md` (Markdown).

### 7.1 Include release notes for user-visible changes
New checks, bug fixes, option changes and behavioral changes all need entries. NFC changes and doc-only changes do not. Fixes to a check or option added in the same release cycle don't need a new entry.

### 7.2 Place entries in the correct section
"New checks", "New check aliases", "Changes in existing checks", "Potentially Breaking Changes" and "Removed checks" each have their place. Changes to clang-tidy itself, or to include-cleaner, go in their own sections.

### 7.3 One entry per check
If the check already has an entry in this release, extend it with a nested list instead of adding a second bullet. Use the `misc-const-correctness` entry as an example. Each change inside the entry is a separate nested item.

### 7.4 Use the standard format
```markdown
- Improved {doc}`bugprone-foo
  <clang-tidy/checks/bugprone/foo>` check by fixing a false positive when
  ...

- New {doc}`bugprone-foo
  <clang-tidy/checks/bugprone/foo>` check.

  <first sentence of the check documentation>
```
Use the full check name with its module. Put a blank line between entries.

### 7.5 Describe the full scope of changes
Mention all affected components, such as the CLI, config and helper scripts.

### 7.6 Keep entries short and user-facing
One sentence is usually enough. Describe the observable behavior ("Fixed a false positive when ..."), not implementation details like AST classes or function names. Don't paste issue links.

### 7.7 Synchronize descriptions across docs, release notes and the header
The one-line description must be identical in the doc's first sentence, the "New checks" entry and the header comment (12.3). This is the most frequent docs comment.

### 7.8 Follow established wording patterns
Use "Improved XXX check by ..." for improvements to existing checks and "Fixed a crash in XXX when ..." for crashes.

### 7.9 Note potentially breaking changes
Default option changes, removed or renamed checks and removed options go in "Potentially Breaking Changes" as well.

### 7.10 Write option references as `` {option}`Name` ``
Don't add the word "option" after them.

---

## 8. Architecture & Code Quality

### 8.1 Implement non-trivial methods in `.cpp` files, not headers
This includes constructors that read options, and overridden methods.

### 8.2 Extract duplicated code into helpers
When patterns repeat with minor variations, extract them into parameterized functions or lambdas.

### 8.3 Don't duplicate code when branching on options
Build up results incrementally rather than duplicating blocks with minor differences.

### 8.4 Keep functions small and readable
Break large `check()` bodies into helpers with clear names.

### 8.5 Use a map or lookup table instead of long if-else chains

### 8.6 Avoid double lookups in containers
Use a single `find()` instead of `contains()` followed by `operator[]`.

### 8.7 Limit the scope of helper functions
Use local lambdas for single-use helpers and `static` for file-scope functions.

### 8.8 Avoid constructing expensive objects repeatedly
Build regexes, matchers and similar objects once, in the constructor, not on each callback.

### 8.9 Avoid premature optimization that hurts readability

### 8.10 Avoid over-engineering
Don't add complexity, or new options in shared analyzers such as `ExceptionAnalyzer`, without clear benefit.

### 8.11 Prefer simpler types over unnecessary wrappers
Don't use `std::optional` when the type already has a natural empty state, such as an empty `StringRef`.

### 8.12 Use a single input type per function
In Python, don't accept both `str` and `List[str]` and branch internally.

### 8.13 Remove dead or useless code
Remove redundant returns, unused bindings and variables, unnecessary casts, and conditions already guaranteed by the matcher.

### 8.14 Remove debug output before merging

### 8.15 Use `clang-format off/on` to preserve readable list formatting

### 8.16 Keep old names working when renaming or removing
When renaming checks or options, keep the old name working as an alias or deprecated option for at least one release, and mention it in the release notes.

### 8.17 Remove obvious and verbose comments
Comments that restate the code ("// Match a static_cast", "// main matcher") or narrate the change are noise, and a common sign of unreviewed AI-generated code. Keep comments only for non-obvious reasoning (11.9).

---

## 9. Naming & Categorization

### 9.1 Check names should not use "don't" or "avoid" in the `bugprone-` category
The category already implies avoidance. Use descriptive noun phrases.

### 9.2 The check category should match the nature of the issue
- `bugprone-` for likely bugs
- `readability-` for style and consistency
- `modernize-` for C++ modernization (should not break code)
- `performance-` for performance
- `portability-` for code that only breaks on some platforms, compilers or flags
- `cppcoreguidelines-` for strict guideline adherence

### 9.3 Use unambiguous, user-facing names
Choose check and option names from the user's point of view, for example `BooleanSolverModel` instead of `BoolModel` and `UseNullptrT` instead of `UseCstddefNullptrT`. Prefer user-facing terminology over internal compiler jargon.

### 9.4 Function names should reflect return types

### 9.5 Name files after check names, not class names

### 9.6 Prefer well-known option names
Reuse established names like `StrictMode`, `IgnoreMacros`, `IncludeStyle` and `AllowedTypes`, with the same meaning they have in other checks.

### 9.7 Use the standard namespace for check modules
Use `clang::tidy::CHECK_CATEGORY` with no additional nesting.

### 9.8 Be consistent with existing naming conventions
Match the prefixes, suffixes and naming patterns established in the codebase.

### 9.9 Name things semantically
Functions should be imperative verb phrases. Enums that discriminate a union or subclass get a `Kind` suffix. Names should say what the value is, for example `SpellingLoc` rather than `ConfigLoc`. Case style is checked by CI.

### 9.10 MISRA/AUTOSAR checks are not accepted
Checks that directly reference MISRA or AUTOSAR rules are not accepted for legal reasons. Generic checks that overlap with those rules are fine if they don't claim to implement or link to them.

---

## 10. PR Discipline

### 10.1 Keep PRs small and focused
Each PR should contain one logical unit of work. Split unrelated changes, design discussions and risky removals into separate PRs, so that a revert stays small.

### 10.2 Don't include unrelated changes
This covers formatting churn, IDE whitespace edits, accidental edits to `ReleaseNotes.md`/`list.md` and entries lost in merge conflicts.

### 10.3 Follow the LLVM AI Tool Policy
Contributions with substantial AI-generated content must say so in the PR description ([AIToolPolicy](https://llvm.org/docs/AIToolPolicy.html)). The author must have reviewed everything. Signs of unreviewed AI output:
- verbose comments that restate code;
- test files whose style doesn't match their neighbours (numbered cases, banners, `[check-name]` suffixes);
- em-dashes;
- long, generic PR descriptions.

If you see these signs, ask about AI use politely, and ask for a concise PR description written by the author.

### 10.4 The PR title must match the actual changes
Update the title and description when the scope changes.

### 10.5 Use the `[clang-tidy]` prefix in PR titles

### 10.6 Include the check name in the PR title

### 10.7 Follow the conventional commit message format
Start with an action verb (Add, Fix, Update, Make).

### 10.8 Link PRs to related issues
Use "Fixes #XXXX" or "Closes https://github.com/llvm/llvm-project/issues/XXXX".

### 10.9 Provide a high-level overview for complex changes

### 10.10 Create follow-up issues for deferred work
When deferring a feature or a known false positive, leave a FIXME and a tracking issue.

### 10.11 Follow the revert policy
Relanded patches must describe what was wrong and how it was fixed.

---

## 11. Design Principles

### 11.1 False negatives are preferable to false positives
When a check cannot be perfectly accurate, it is better to miss some true positives than to report incorrect warnings.

### 11.2 Consider making behavior configurable via options
When behavior might not be universally desired, put it behind an option. Equally, question options that nobody would turn off.

### 11.3 Expose options with safe defaults
Default to the safest behavior for ordinary users. Do not flag `StringRef` usage in option storage (for example `std::vector<StringRef>` from `parseStringList`) as a dangling-reference risk: the check infrastructure owns the option strings, and they stay valid for the check's lifetime. Every option needs `storeOptions` and documentation.

### 11.4 Prefer a single multi-level option over multiple booleans
Consolidate related booleans into an option with enumerated levels.

### 11.5 Be cautious with warnings in macro contexts
Macro expansions can produce confusing diagnostics. Consider suppressing them by default.

### 11.6 Verify that fix-its produce correct output
Fixes that produce code that doesn't compile, or that changes meaning, must be caught.

### 11.7 Use `--enable-check-profile` for performance claims
Ask for check-specific profile data rather than overall benchmarks.

### 11.8 Leave FIXME comments for temporary workarounds

### 11.9 Add comments explaining non-obvious logic
Regex patterns, magic values and complex algorithms need inline explanation. Do not request comments for well-known C++ patterns, or for anything obvious to experienced LLVM developers.

### 11.10 Use type aliases for complex types

### 11.11 Gather maintainer consensus before adding third-party config files
Adding `.editorconfig`, `.vscode/` and similar files requires broader agreement.

### 11.12 Avoid text duplication
Reference existing descriptions instead of repeating them.

### 11.13 Use `.git-blame-ignore-revs` only for large-scale reformatting

### 11.14 Respect minimum version requirements
Code must work with the minimum supported versions: Python 3.8 and C++17.

### 11.15 Always include messages in assertions
Write `assert(Ptr && "Ptr must not be null")`.

### 11.16 Use `[[maybe_unused]]` for assert-only values

### 11.17 Use `report_fatal_error` for unrecoverable user-triggered errors
For invalid user configuration in checks, prefer `configurationDiag()`.

### 11.18 Beware of pointer non-determinism
Pointers have no relative ordering. With pointer-keyed sets and maps, sort before iterating when order matters. Prefer `MapVector`, `SetVector` or a sorted vector for deterministic iteration.

---

## 12. New Check Checklist

### 12.1 Create the check with `add_new_check.py`
The script generates the check skeleton, test, docs, `list.md` entry and release note in the expected format. Files that deviate from the generated skeleton are a red flag.

### 12.2 Use the modern license header in new `.cpp`/`.h` files (6.26)

### 12.3 Write the header comment correctly
The header has a `///` comment with the one-sentence description, identical to the doc's first sentence (7.7), followed by:
```cpp
/// For the user-facing documentation see:
/// https://clang.llvm.org/extra/clang-tidy/checks/<module>/<check-name>.html
```
The link uses https and the module/check path.

### 12.4 Keep registration and build lists in alphabetical order
This applies to `registerCheck<...>("...")` in `<Module>TidyModule.cpp` and to `CMakeLists.txt` sources. CI does not check these.

### 12.5 Mirror new dependencies in Bazel
When a check adds a dependency on another module or library, update `utils/bazel/llvm-project-overlay/clang-tools-extra/clang-tidy/BUILD.bazel` accordingly.

### 12.6 Write docs in Markdown and add a `list.md` entry (Section 6)

### 12.7 Store every option in `storeOptions`, and document it

### 12.8 Move checks instead of copying them
When moving or renaming a check, use `rename_check.py` or `git mv` instead of copying files. Keep an alias with a redirect page and add release notes for both names.
