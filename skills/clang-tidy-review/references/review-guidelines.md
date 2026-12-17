# Code Review Guidelines

Use this checklist to review changes against the [LLVM Coding Standards](https://llvm.org/docs/CodingStandards.html), [LLVM Programmer's Manual](https://llvm.org/docs/ProgrammersManual.html), [clang-tidy Contributing guide](https://clang.llvm.org/extra/clang-tidy/Contributing.html) and [LLVM AI Tool Policy](https://llvm.org/docs/AIToolPolicy.html).
It also includes local conventions and ideas for finding bugs.
Check the implementation, tests and configuration at the reviewed revision before claiming that LLVM requires a particular change.

## Severity

| Level | When to use it |
|---|---|
| **Critical** | A demonstrable blocker such as a crash, incorrect behavior, a broken build, an unsafe fix or an entirely untested new check. Give a reproducer or explain the failing path. |
| **Suggestion** | A concrete gap in coverage, documentation or maintainability. Explain what the change would improve. |
| **Nit** | A small, optional improvement to style, layout, naming or wording. Keep only the most helpful ones. |

**[Nit]** marks preferences that never block approval on their own.
If a related issue changes behavior, report the actual defect separately.
For example, a preferred option description is a nit, while an incorrect documented default can mislead users.
Unmarked entries are prompts for investigation. Only report a finding supported by the diff and its context.

## Do NOT flag

- **Routine formatting in non-test code.** The [format workflow](https://github.com/llvm/llvm-project/blob/main/.github/workflows/pr-code-format.yml) uses `git clang-format` and `darker` on eligible changes.
  `clang-tools-extra/test/.clang-format` disables clang-format for test sources. Treat manual test formatting as a nit.
- **Routine style diagnostics already covered by lint.** The [lint workflow](https://github.com/llvm/llvm-project/blob/main/.github/workflows/pr-code-lint.yml) checks eligible changed lines under `clang-tools-extra/clang-tidy/`.
  The [module configuration](https://github.com/llvm/llvm-project/blob/main/clang-tools-extra/clang-tidy/.clang-tidy) inherits the repository configuration.
  Typical examples include local `const`, identifier case, include order, header guards, `else` after `return`, file-local `static`, redundant casts and `inline`, range wrappers, range-for conversion and copies, `std::endl` and `auto *` qualification.
  Report a separate correctness problem if one exists.
- **Sorting covered by lit.** [check_alphabetical_order.py](https://github.com/llvm/llvm-project/blob/main/clang-tools-extra/clang-tidy/tool/check_alphabetical_order.py) sorts `list.md` tables and the release-note sections "New checks", "New check aliases" and "Changes in existing checks".
  See 12.4 for registration and CMake lists.
- **Documentation line length.** The [80-column limit excludes documentation](https://llvm.org/docs/CodingStandards.html#fit-into-80-columns), including release notes. See 6.28.
- **Process outside the diff.** Skip approval counts, reviewer availability, rebasing, CI status, email visibility and unresolved conversations.
- **Guesses about authorship.** Assess technical quality directly. See 10.3.

---

## 0. The Golden Rule

Follow the style of nearby code, tests, documentation and release notes.
Skip nits that would introduce churn or contradict the surrounding file.

---

## 1. Whitespace & Characters (files clang-format does not cover)

### 1.1 Avoid accidental trailing whitespace [Nit]
Preserve intentional whitespace in test inputs, expected output and Markdown hard breaks.

### 1.2 End text files with a newline [Nit]
Allow tests that intentionally exercise a missing final newline.

### 1.3 Keep prose readable [Nit]
Use clear English and follow local punctuation conventions.
Preserve Unicode in identifiers, examples, quotations and tests where it matters.

---

## 2. Code Style & Conventions

### 2.1 Use `StringRef` for borrowed strings
Prefer `StringRef` for non-owning string parameters.
Only store or return a view when its backing storage outlives all uses (11.3).
Use owned storage such as `std::string` when necessary.
**[Nit]** In `namespace clang`, `clang/Basic/LLVM.h` brings `StringRef`, `SmallVector` and `ArrayRef` into scope, so the `llvm::` prefix is often optional.

### 2.2 Consider `llvm::Twine` for immediate string concatenation [Nit]
Use `(llvm::Twine(A) + B + C).str()` when it avoids intermediate allocations.
Consume a `Twine` within the lifetime of its operands.

### 2.3 Prefer early return to reduce nesting and diff size [Nit]
Instead of wrapping large code blocks inside an `if` body, use an early return with the negated condition.

### 2.4 Combine conditions [Nit]
Consider a C++17 `if` initializer such as `if (const auto *X = ...; X && ...)` to reduce nesting and scope.

### 2.5 Omit braces for simple single statements [Nit]
Follow the [LLVM brace rules](https://llvm.org/docs/CodingStandards.html#don-t-use-braces-on-simple-single-statement-bodies-of-if-else-loop-statements).
Keep braces for complex bodies, non-hoistable comments, dangling-else risks, and throughout a chain if any branch needs them.

### 2.6 Use `auto` when it improves readability [Nit]
The type can be obvious from context, as with casts, `getNodeAs<T>`, constructors and iterators.
Spell it out when the reader would otherwise have to look up the return type.

### 2.7 Use `!` instead of `not` [Nit]

### 2.8 Prefer `isInvalid()` over `!isValid()` [Nit]
Prefer the direct predicate when both forms have the same meaning.

### 2.9 Keep anonymous namespaces small [Nit]
Use them for local classes and private matchers.
Group related definitions when that helps readability.

### 2.10 Use `std::next` over iterator arithmetic [Nit]

### 2.11 Use conventional iterator names [Nit]
Name iterators `It`, `I`/`E` and similar.

### 2.12 Return boolean expressions directly [Nit]
Write `return expression;` instead of `if (...) return true; else return false;`.

### 2.13 Prefer `return` over `break` in switch statements [Nit]
When the function should exit after a case, use `return`.

### 2.14 Use positive boolean variable names [Nit]
Avoid double negation. Prefer `PossiblyFunctionLike` over `PossiblyNotFunctionLike`.

### 2.15 Choose containers by semantics and cost
Consider `SmallVector<T>` for small owned sequences and `ArrayRef<T>` for borrowed views.
Check the lifetime of any view that escapes its scope.
Consider `SmallPtrSet`, `DenseSet`, `StringSet`, `StringMap` or `DenseMap` when their key, ordering and invalidation semantics fit.
Keep ordered containers when the algorithm depends on their ordering.

### 2.16 Use `static constexpr llvm::StringLiteral` for string constants [Nit]
Prefer it over `const char *`.

### 2.17 Declare variables close to their first use [Nit]

### 2.18 Put early-return checks before variable declarations [Nit]
Avoid declaring variables that are unused on the early-exit path.

### 2.19 Avoid reserved identifiers in test code [Nit]
Avoid reserved names such as `__example` or `_Example` unless they are part of the test.

### 2.20 Use `dyn_cast_if_present` for null-safe casts
When the input pointer might be null, `dyn_cast_if_present` can also fold a separate null check into the cast.

### 2.21 Comments: `//` for normal, `///` for doxygen [Nit]
Use C89-compatible comments in headers that need to support C89.

### 2.22 No RTTI or exceptions
`dynamic_cast<>` is not allowed. Use LLVM's `isa<>`, `cast<>` and `dyn_cast<>`.

### 2.23 Use the same `struct`/`class` keyword everywhere
Keep declarations and definitions consistent to avoid mismatched-tag warnings and ABI issues.
**[Nit]** Prefer `struct` for simple public data aggregates.

### 2.24 Minimize `#include`s [Nit]
Use forward declarations when an incomplete type suffices.
Suggest removing an include only when it is unused or the dependency is intentionally provided by another header.
Keep headers self-contained (2.38).

### 2.25 Use `continue` to simplify loops [Nit]

### 2.26 Turn predicate loops into predicate functions [Nit]
Extract complex loop conditions into named predicate functions, or use `llvm::any_of`/`llvm::count_if`/`llvm::equal`.

### 2.27 Avoid dynamic initialization of globals in libraries

### 2.28 Prefer parentheses for constructor calls where the choice is stylistic [Nit]
Preserve aggregate initialization, initializer-list overload selection and narrowing checks.

### 2.29 Avoid `using namespace std` in LLVM implementation code
Keep namespace directives out of public headers.
**[Nit]** In implementation files, use explicit `std::` qualification.

### 2.30 Avoid `#include <iostream>` in LLVM libraries

### 2.31 Use `llvm_unreachable` for impossible code paths
Use `llvm_unreachable` only for paths proven impossible, including in release builds.
Handle invalid user input explicitly.

### 2.32 Prefer `llvm::Error` or `Expected<T>` for recoverable errors in new APIs
Respect existing error conventions at API boundaries.

### 2.33 No `default` label in exhaustive enum switches
Omit `default:` in fully covered switches over enumerations to keep `-Wswitch` warnings.

### 2.34 Prefer preincrement (`++X`) when the old value is unused [Nit]

### 2.35 Use `llvm::sort` over `std::sort` [Nit]
With `LLVM_ENABLE_EXPENSIVE_CHECKS=ON`, `llvm::sort` can expose accidental dependencies on the ordering of equivalent elements.

### 2.36 Prefer `raw_ostream` for LLVM output [Nit]

### 2.37 Don't re-evaluate `end()` in loops [Nit]
Cache `end()` when the container isn't mutated, in loops that cannot be range-based.

### 2.38 Self-contained headers
Header files should compile on their own and end in `.h`. Non-header includes should end in `.inc`.

### 2.39 Virtual method anchor
If a class has a vtable and is defined in a header, it must have at least one out-of-line virtual method.

### 2.40 Don't put internal interfaces in public headers

### 2.41 Restrict visibility
Functions and variables should have the most restricted visibility possible.

### 2.42 Use structured bindings [Nit]
Prefer `const auto &[Key, Value] = ...` when it reads better and a reference is appropriate.

### 2.43 Pass only what is needed [Nit]
Helpers should take `const SourceManager &` or `const ASTContext &` instead of the whole `MatchResult`.

---

## 3. AST Matchers & Check Design

### 3.1 Push simple filters into matchers where useful
Express cheap, selective predicates in the matcher when this simplifies the callback.
Keep logic that depends on several bindings, source text or state in `check()` when clearer there.
For example, an option can control whether variadic functions are matched.

```cpp
const auto Function = IgnoreVariadic ? functionDecl(unless(isVariadic()))
                                     : functionDecl();
Finder->addMatcher(Function.bind("function"), this);
```

Check availability before suggesting a matcher.
For example, `isOverloaded()` in `modernize/UseStringViewCheck.cpp` is private to that file (3.25).

### 3.2 Check binding guarantees across all registrations
An assertion can document a binding only if every path into the callback binds that name with the expected type.
Check separate `addMatcher` registrations that share a callback, `optionally` and alternatives in `anyOf`.
For example, `readability/MagicNumbersCheck.cpp` registers separate integer and floating-point matchers.
A null check is necessary when the other matcher fired.

### 3.3 Use assertions to document invariants [Nit]

### 3.4 Keep runtime handling for recoverable cases
Assertions can disappear in release builds.
Verify the invariant before recommending removal of a defensive check.

### 3.5 Choose the scope of the traversal kind [Nit]
Use `getCheckTraversalKind()` for a common traversal policy and `traverse()` where a particular matcher needs a different policy.

### 3.6 Consider `TK_IgnoreUnlessSpelledInSource` for source-level checks
This traversal can skip implicit code and template instantiations.
Verify that the check still sees the nodes and bindings it needs, especially when it depends on instantiated types.

### 3.7 Verify equivalence before removing template or implicit-node filters
`TK_IgnoreUnlessSpelledInSource` does not guarantee that `unless(isInTemplateInstantiation())` is redundant.
A statement shared between a template definition and its instantiation can have an instantiation ancestor.
In the following example, compare `binaryOperator()` with `binaryOperator(unless(isInTemplateInstantiation()))` under that traversal.

```cpp
int j;
template <typename T> void f(T t) { j += 42; }
void g() { f(0); }
```

The filter can exclude the shared `j += 42` even when traversal visits it only once.
See the [shared-statement example for isInTemplateInstantiation](https://github.com/llvm/llvm-project/blob/1db5a2c3a2fd07f8237f185b85809b81d85122b6/clang/include/clang/ASTMatchers/ASTMatchers.h#L6890-L6906).
Also compare bindings and diagnostics before removing `ignoringImpCasts` or `ignoringImplicit`.

### 3.8 Respect system header settings
Clang-tidy filters system header diagnostics by default.
Use `unless(isExpansionInSystemHeader())` when the check should skip these matches even when the user enables system header diagnostics.

### 3.9 Be cautious with `TK_AsIs`
It may cause false positives on template specializations where only some instantiations match.

### 3.10 Use existing specific matchers over manual filtering
Check the [AST Matcher Reference](https://clang.llvm.org/docs/LibASTMatchersReference.html) before writing code. Examples: `cxxConversionDecl`, `hasAnyName`, `argumentCountIs`, `argumentCountAtLeast`, `templateArgumentCountIs`, `hasTemplateArgument`, `explicitCastExpr`, `hasTypeLoc`, `arrayTypeLoc`, `isNoReturn`.

### 3.11 Use `has` when only direct children should match
Test a nested case if `hasDescendant` might match a different construct.

### 3.12 Order matcher predicates by cost
Narrowing matchers like `isVariadic()`, `hasName()` and `isConst()` are cheap. Traversal matchers like `has`, `hasDescendant` and `forEach`, and regex name matchers, are expensive. Put cheap, selective predicates first when this preserves binding dependencies and semantics.

### 3.13 Use distinct binding names for different roles [Nit]

### 3.14 Factor out common sub-expressions [Nit]
If every entry in `anyOf` has the same wrapper, move it outside. Use `mapAnyOf(declRefExpr, memberExpr).with(...)` for the same constraint on several node kinds.

### 3.15 Move reusable matchers to shared locations
Consider `utils/Matchers.h` or the main matcher library when multiple checks need the same predicate.

### 3.16 Override `isLanguageVersionSupported` for language-specific checks
Don't silently do nothing. The supported languages must match reality, including C where it applies (for example, C23 has `constexpr`), and must match the tests (5.4).

### 3.17 Wrap ternary matcher branches for type compatibility
Both branches must have compatible types. Wrap with `stmt()` or similar.

### 3.18 Check the lifetime of static matcher state
Watch for cached matchers that retain per-check options or references to an earlier AST.

### 3.19 Avoid unnecessary lambdas [Nit]
If a lambda just wraps a direct expression, assign the expression directly.

### 3.20 Consider the cost of parent traversal
`hasParent`, `hasAncestor` and `getParents()` can trigger lazy construction of an AST parent map.
Consider starting at an outer node and matching down when that keeps the same bindings and avoids repeated searches.
Check actual costs before claiming a speedup.

### 3.21 Use `DeclContext` for declaration relationships
Use `hasDeclContext` when the semantic declaration context is what matters.
For out-of-line definitions the lexical context can differ.

### 3.22 Combine equivalent alternatives [Nit]
Use `hasAnyOperatorName` when several operators should trigger the same callback.

```cpp
Finder->addMatcher(binaryOperator(hasAnyOperatorName("!=", "==")), this);
```

`anyOf` can short-circuit after a successful branch.
Keep separate registrations when overlapping matches must trigger independent callbacks.

### 3.23 Compare template patterns and instantiations
Instantiations can provide concrete types and introduce implicit conversions or `MaterializeTemporaryExpr` nodes.
Look for dependent types such as `DependentNameType` and unresolved lookup expressions in the template pattern.
Use an AST dump from a compatible Clang version. [Clang removed the separate `ElaboratedType` node](https://github.com/llvm/llvm-project/pull/147835).

### 3.24 Check `applyFirst` with `forEachXXX` matchers
When a transformer produces multiple bindings, verify which rule applies to each match and check for overlapping edits.

### 3.25 Put custom `AST_MATCHER`s in an anonymous namespace inside `namespace clang::tidy::<module>` [Nit]
Use the surrounding file's `using` declarations or qualify matcher names as needed.
Consider a custom matcher for a reusable predicate. Keep helpers for logic that needs callback state.

### 3.26 Bind optional nodes instead of searching for them in `check()` [Nit]
Use `optionally(expr(...).bind("x"))`, and `equalsBoundNode` to relate nodes, instead of walking parents or children in `check()`.

### 3.27 Choose the type and name semantics the check needs
Use `hasType(hasCanonicalType(...))` or `hasUnqualifiedDesugaredType` when aliases should match.
Canonicalizing `int` does not include `short`.
For an integer family consider `isInteger()` and check whether `bool` and character types belong.
Preserve spelling or qualifiers when they are the subject of the diagnostic.
Use qualified names such as `::std::isalpha` to exclude unrelated functions and methods.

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

### 3.30 Check whether the relevant expression can be evaluated
Examine operands of `decltype`, `sizeof`, `noexcept` and requirements in a requires-expression.
In C, a variable-length array bound can be evaluated, as in `sizeof(int[++n])`.
A lambda body can run when the closure is called later.
Distinguish constant evaluation from an unevaluated operand.
`matchers::hasUnevaluatedContext()` matches specific enclosing expressions in `utils/Matchers.h`. Check its supported cases and the path to the candidate node.

---

## 4. Diagnostics & Fix-its

### 4.1 Start diagnostic messages with lowercase text and omit the trailing period [Nit]
Preserve the spelling of identifiers, proper names and acronyms.

### 4.2 Messages are self-contained and actionable
Explain the problem and the recommended change in terms the user can understand without reading the implementation.

### 4.3 Use note diagnostics for per-item details
Keep the main warning concise and emit individual items as separate notes. Don't emit two warnings for one problem.

### 4.4 Include enough context
Name the relevant identifiers and values.
Use a source range to highlight long expressions.

### 4.5 Check quotes in the rendered diagnostic
Use single quotes for code such as `'const'` and `'std::has_one_bit'`.
Clang already quotes arguments such as `QualType`, `NamedDecl *` and `DeclarationName`.
Use `%0` for those arguments. For plain strings that need quoting, use `'%0'` or `%quoted0`.
See [Clang diagnostic formatting](https://clang.llvm.org/docs/InternalsManual.html#the-format-string).

### 4.6 Use `%0`/`%1` placeholders and `%select{...}` [Nit]
Follow clang diagnostic conventions. Don't build messages by string concatenation or duplicate `diag()` calls that differ in one word.

### 4.7 Keep a valid warning when a safe fix is unavailable
Only diagnose when the problem itself is established.

### 4.8 Check ordinary and note-based fixes
Check that all affected uses still compile and preserve the intended meaning.
Omit unsafe fixes. Moving one to a note still allows users to apply it with `--fix-notes`.

### 4.9 Build fix-its from AST ranges
Prefer AST or lexer ranges to hand-computed offsets.
Check token boundaries, comments, surrounding declarations and whitespace in the raw result.
[clang-tidy disables formatting by default](https://clang.llvm.org/extra/clang-tidy/index.html), so include any necessary separators and indentation.
For inserted newlines, follow the file's style, for example with `SM.getBufferData(FID).detectEOL()`.

---

## 5. Testing Requirements

### 5.1 Match enough diagnostic text to catch regressions
Check the full stable text of each distinct diagnostic at least once.
Use focused patterns for variable portions and avoid wildcards that hide the change under test.
**[Nit]** Follow nearby tests for optional `[check-name]` suffixes when only one check runs.
The [test generator](https://github.com/llvm/llvm-project/blob/main/clang-tools-extra/clang-tidy/add_new_check.py) includes the suffix.
Keep it when it identifies which check emitted a warning.

### 5.2 Add both positive and negative tests

### 5.3 Choose edge cases relevant to the change
Use the [robustness checklist](robust-check-guidelines.md) to identify a plausible failure that current tests would miss.
Avoid asking for a test matrix unrelated to the check's scope.

### 5.4 Exercise the supported language modes
Compare the test matrix with `isLanguageVersionSupported()` and the changed behavior.
Consider `-std=c++98-or-later` for checks supporting all C++ versions and `-std=c99-or-later` when testing C.
For version-specific behavior use a fixed version, a range such as `-std=c17-or-earlier`, or separate expectations (5.7).
Without `-std`, [check_clang_tidy.py](https://github.com/llvm/llvm-project/blob/main/clang-tools-extra/test/clang-tidy/check_clang_tidy.py) defaults to `c++11-or-later` for C++ and `c99-or-later` for C.

### 5.5 Do not increase the minimum language standard in existing tests
Preserve coverage for older language modes that are still supported.
Use a separate test or a feature guard such as `#if __cplusplus >= 202002L` for C++20 code.

### 5.6 Use the correct standard for the features being tested

### 5.7 Separate files or suffixes when behavior differs by standard
Use separate files or multiple RUN lines with `-check-suffix` or `-check-suffixes` to select the expectations for each run.

### 5.8 Use the universal std mock headers
`%check_clang_tidy` already passes `-isystem .../Inputs/Headers/std`, so write `#include <vector>`, `<string>`, `<utility>` and so on, when those mocks cover the scenario. Avoid duplicate include paths and unnecessary inline `namespace std { ... }` mocks. If a declaration is missing, add it to the right mock header under `test/clang-tidy/checkers/Inputs/Headers/std/`, in the header the standard puts it in.

### 5.9 Tests should not depend on real system headers

### 5.10 Tests should not depend on the platform
Avoid unavailable shell tools.
For target-specific types such as `__int128`, select an appropriate target or use the relevant lit feature guard.

### 5.11 Keep explanatory test comments focused [Nit]
Remove repetitive banners and comments that merely repeat the expectation.
Keep explanations of subtle behavior, regression history and deliberate omissions.

### 5.12 Distinguish unexpected diagnostics from unexpected edits
With `CHECK-MESSAGES`, the harness rejects unmatched warnings and errors. `CHECK-NOTES` also checks notes.
A negative case in such a test usually needs no extra message directive.
A run with only `CHECK-FIXES` directives does not verify diagnostics.
With no active FileCheck directives, the default harness mode expects no diagnostics.
Use explicit negative patterns when they verify something the harness would otherwise miss.

### 5.13 Test fixes and code that must remain unchanged
Use `CHECK-FIXES` to verify the expected output, including unchanged lines when an unwanted edit would be a regression.
Use `CHECK-FIXES-NOT` to exclude an unwanted insertion or confirm a deletion where useful.
Verify surrounding code after deletions.
See the [clang-tidy testing guide](https://clang.llvm.org/extra/clang-tidy/Contributing.html#testing-checks).
The harness normally runs `--fix`. Add `--fix-notes` when testing a fix attached to a note.

### 5.14 Test diagnostic notes
Use `CHECK-NOTES` for both warnings and notes when note text or location matters.
The harness rejects mixing `CHECK-NOTES` and `CHECK-MESSAGES` for the same suffix.

### 5.15 Split long RUN lines [Nit]
Use line continuation (`\`) for long `-config` options.

### 5.16 Add tests to existing test files when possible [Nit]
Prefer extending an existing file, or adding a RUN line to it, over creating a new file such as `check-gh12345.cpp`.

### 5.17 Give test entities meaningful names [Nit]
Use names like `Base`/`Derived` or `Person`, not `a1` or `weird_case`.

### 5.18 Avoid built-ins in test code [Nit]
Use standard constructs when possible.

### 5.19 Don't add `GH-XXXX` namespaces to small test files [Nit]
`git blame` serves that purpose.

### 5.20 Keep false-positive tests for regression detection
Keep regression cases when fixing a false positive. Update the expected diagnostics so the test catches a recurrence.
For unresolved cases, document the current behavior and desired outcome with a FIXME when useful.

### 5.21 Run new checks on real codebases
For new checks and large behavior changes, ask whether the author ran the check on LLVM or other real projects and whether the fixed code still compiles.

### 5.22 Check meaningful behavior and regression coverage
Inspect existing lit and unit tests before asking for new ones.
Request a minimal test when changed behavior or a plausible regression is uncovered.
A refactor with unchanged behavior may need no new tests.
Do not infer dead code from a lack of test coverage.

### 5.23 Place tests with related cases [Nit]
Check tests normally live under `clang-tools-extra/test/clang-tidy/checkers/<module>/`.
Also consider `infrastructure/` or `clang-tools-extra/unittests/clang-tidy/` for shared code.

### 5.24 Prefer exact diagnostic locations
Use `[[@LINE-1]]:13` where stable.
Check the column when it distinguishes the intended token from a nearby one.
Allow patterns when locations legitimately vary.

### 5.25 Avoid redundant anchors in full-line checks [Nit]
`CHECK-FIXES` uses `--match-full-lines` by default.
With `--match-partial-fixes` the harness uses `--strict-whitespace` instead, so `{{^}}` and `{{$}}` can still matter.

### 5.26 Use `%check_clang_tidy` [Nit]
Don't use raw `clang-tidy ... | FileCheck` RUN lines unless needed. Don't pass flags that the script already adds, and don't leave a bare `--` when no extra arguments follow.

### 5.27 Format test code by hand [Nit]
Prefer consistent indentation and readable grouping.
Preserve deliberate layout and whitespace used to exercise locations, lexing or fix-its.

---

## 6. Documentation Standards

New check docs normally live in `clang-tools-extra/docs/clang-tidy/checks/<module>/<check>.md` and use **MyST Markdown**.
Some check pages, `Contributing.rst` and `index.rst` still use reStructuredText.
Follow the existing format in focused edits. For conversions see [#210467](https://github.com/llvm/llvm-project/pull/210467) and [#232207](https://github.com/llvm/llvm-project/pull/232207).

### 6.1 Prefer direct summaries [Nit]
Start with what the check does, such as "Finds uses of ...".

### 6.2 Make the summary sentence its own paragraph [Nit]
It can be reused in the release notes and header comment (7.7).

### 6.3 Code markup [Nit]
Use single backticks for inline code in Markdown and double backticks for inline literals in reStructuredText.

### 6.4 Refer to options with roles
In Markdown use `` {option}`OptionName` `` or a link such as `` [`OptionName`](#check-name-option-name) ``.
In reStructuredText use `` :option:`OptionName` ``.
Verify that the reference resolves.

### 6.5 Cross-references
Use `` {doc}`bugprone-foo <../bugprone/foo>` `` for other checks and `` {program}`clang-tidy` `` for tools.
**[Nit]** Treat equivalent working markup as a style preference.

### 6.6 Page structure [Nit]
Follow adjacent pages and the generated `{title}` directive and heading.
For example, see `readability/ambiguous-smartptr-reset-call.md` for option anchors, `{option}` blocks and language tags.
Use a longer outer fence when a directive contains fenced code.

### 6.7 Document limitations that affect users
Explain known false positives, unsupported inputs and other limitations that change how users should interpret results.

### 6.8 Document what to use instead
When flagging a pattern, explain the recommended alternative.

### 6.9 Provide before/after code examples
If a page promises an automatic fix, compare the example with actual output.
Distinguish manual alternatives from changes applied by `--fix` or `--fix-notes`.

### 6.10 Prefer placing the options section last [Nit]

### 6.11 Document the actual default
Compare the documented value with the implementation and any module or alias overrides.
**[Nit]** Follow nearby wording, usually "Default is `X`." at the end of the description.
Use `true` and `false` for booleans and make empty defaults unambiguous.

### 6.12 Make built-in defaults easy to find
Document built-in lists where users can see whether an option augments or replaces them.

### 6.13 Document regex support explicitly

### 6.14 Document how to suppress diagnostics

### 6.15 Don't remove existing documentation when redirecting checks
Preserve content when creating aliases, and note differences in option defaults.

### 6.16 Keep CERT/standard reference links in alias docs

### 6.17 Put detailed user documentation on the check page [Nit]
Keep the header summary short (12.3).
Mention relevant behavior such as skipped overloads on the page.

### 6.18 Keep documentation concise [Nit]
Omit repetitive text, tangential implementation details and unnecessary YAML examples.
Keep examples that clarify a non-obvious configuration or behavior.
Check technical claims independently, especially performance claims.

### 6.19 One construct per line in nested code examples [Nit]

### 6.20 Add hyperlinks for external tools and standards [Nit]

### 6.21 Grammar, spelling and terminology [Nit]
Prefer "check", "fix-it", "Boolean", "bit field" and "De Morgan's".
Use terminology familiar to users.

### 6.22 Use consistent terminology [Nit]
Preserve distinctions that matter, such as declaration versus definition.

### 6.23 Write comments as English prose [Nit]
Use complete sentences where appropriate and explain non-obvious reasoning.

### 6.24 Document non-trivial classes with doxygen [Nit]
Every non-trivial class should have a `///` doxygen comment block.

### 6.25 Use doxygen parameter conventions [Nit]
Use `\p name` to refer to parameters in prose, `\param name` to document them, `\returns` for return values and `\code ... \endcode` for examples.

### 6.26 Include the LLVM license header in new implementation files
Follow `add_new_check.py` for new `.cpp` and `.h` files.
**[Nit]** The current template starts with `//===----------------------------------------------------------------------===//` and omits the filename and editor mode line.

### 6.27 Prefer removing obsolete commented-out code [Nit]
Use `#if 0` for intentionally disabled blocks when they need to remain.

### 6.28 Use one sentence per line for new documentation prose [Nit]
LLVM's [documentation convention](https://llvm.org/docs/CodingStandards.html#fit-into-80-columns) applies to prose, including release notes.
Keep tables, examples and directives valid and avoid reflowing unrelated text.

### 6.29 Check what readers will infer from the whole passage
Read the changed text with the preceding and following paragraphs at the reviewed SHA. What general rule will readers infer, and where will they expect it to apply?
Compare that reading with the implementation. Check whether the examples illustrate the rule and answer the user's question in the PR or linked issue.
Even accurate examples can make an ordinary case look exceptional if the text singles it out and treats the others as an afterthought. Check for real exceptions or differences in precedence before grouping cases together.
If the structure misleads, name the specific false impression and suggest replacement wording that states the shared rule once, reusing it if already present, then gives representative examples. Preserve any differences that affect the result.
Normally report this as a Suggestion. A preference for a different order or phrasing that leaves the meaning intact is a Nit.

---

## 7. Release Notes

Release notes live in `clang-tools-extra/docs/ReleaseNotes.md`.

### 7.1 Include release notes for user-visible changes
Look for entries covering new checks, bug fixes, options and observable behavior changes.
NFC refactors and documentation-only changes typically need none.
For changes to a check or option introduced in the same release, look for an updated existing description before requesting another entry.

### 7.2 Place entries in the correct section
"New checks", "New check aliases", "Changes in existing checks", "Potentially Breaking Changes" and "Removed checks" each have their place. Changes to clang-tidy itself, or to include-cleaner, go in their own sections.

### 7.3 Consolidate changes within a section
In "Changes in existing checks", extend the check's entry with a nested list for multiple changes.
The alphabetical-order test also checks for duplicates in this section.
A breaking change may warrant a separate mention elsewhere (7.9).

### 7.4 Use the standard format
Include the module in the check name and link to its page.
Here are examples for an existing check and a new one.

```markdown
- Improved {doc}`bugprone-foo <clang-tidy/checks/bugprone/foo>` check by fixing a false positive in lambdas.

- New {doc}`bugprone-bar <clang-tidy/checks/bugprone/bar>` check.

  Finds calls to deprecated library functions.
```

### 7.5 Describe the full scope of changes
Mention all affected components, such as the CLI, config and helper scripts.

### 7.6 Keep entries short and user-facing [Nit]
Describe observable behavior and explain when users are affected.
Omit implementation details that do not help users.

### 7.7 Keep descriptions consistent across docs, release notes and the header
For new checks compare the opening sentence, the "New checks" entry and the header summary (12.3).
Flag discrepancies in meaning. **[Nit]** Reusing the same wording can help consistency.
For existing checks, describe the change in the release note.

### 7.8 Follow established wording patterns [Nit]
Use "Improved XXX check by ..." for improvements to existing checks and "Fixed a crash in XXX when ..." for crashes.

### 7.9 Note potentially breaking changes
Check whether changed defaults, renames and removals need a migration note in "Potentially Breaking Changes".

### 7.10 Write option references as `` {option}`Name` `` [Nit]
Don't add the word "option" after them.

---

## 8. Architecture & Code Quality

### 8.1 Implement non-trivial methods in `.cpp` files, not headers [Nit]
Simple forwarding constructors and short inline overrides can follow the existing style.

### 8.2 Extract duplicated code into helpers
When patterns repeat with minor variations, extract them into parameterized functions or lambdas.

### 8.3 Don't duplicate code when branching on options
Build up results incrementally rather than duplicating blocks with minor differences.

### 8.4 Keep functions small and readable
Break large `check()` bodies into helpers with clear names.

### 8.5 Use a map or lookup table instead of long if-else chains [Nit]

### 8.6 Avoid double lookups in containers [Nit]
Use a single `find()` instead of `contains()` followed by `operator[]`.

### 8.7 Limit the scope of helper functions [Nit]
Use local lambdas for single-use helpers and `static` for file-scope functions.

### 8.8 Avoid constructing expensive objects repeatedly
Consider compiling regular expressions in the constructor and building matchers during registration when independent of individual matches.

### 8.9 Avoid premature optimization that hurts readability

### 8.10 Avoid over-engineering
Don't add complexity, or new options in shared analyzers such as `ExceptionAnalyzer`, without clear benefit.

### 8.11 Prefer simpler types over unnecessary wrappers
Keep `std::optional` when absence and an empty value mean different things.

### 8.12 Prefer simple input contracts [Nit]
In Python, consider normalizing multiple accepted input types at the API boundary.

### 8.13 Remove dead or useless code
Remove redundant returns, unused bindings and variables, unnecessary casts, and conditions already guaranteed by the matcher.

### 8.14 Remove debug output before merging

### 8.15 Use `clang-format off/on` to preserve readable list formatting [Nit]

### 8.16 Check compatibility when renaming or removing
Consider an alias, deprecation or migration guidance for existing configurations.
Check the project's current compatibility policy before prescribing a transition period.

### 8.17 Remove obvious or repetitive comments [Nit]
Keep comments that explain limitations, invariants or non-obvious choices (11.9).

---

## 9. Naming & Categorization

### 9.1 Use descriptive names in the `bugprone-` category [Nit]
A noun phrase describing the bug can be clearer than an instruction to avoid it.

### 9.2 The check category should match the nature of the issue
- `bugprone-` for likely bugs
- `readability-` for style and consistency
- `modernize-` for C++ modernization (should not break code)
- `performance-` for performance
- `portability-` for code that only breaks on some platforms, compilers or flags
- `cppcoreguidelines-` for strict guideline adherence

### 9.3 Use unambiguous, user-facing names
Choose check and option names from the user's point of view, for example `BooleanSolverModel` instead of `BoolModel` and `UseNullptrT` instead of `UseCstddefNullptrT`. Prefer user-facing terminology over internal compiler jargon.

### 9.4 Function names should reflect return types [Nit]

### 9.5 Follow local file naming conventions [Nit]
The generator uses CamelCase class names for implementation files and the short check name for test and documentation files.

### 9.6 Prefer well-known option names [Nit]
Reuse established names like `StrictMode`, `IgnoreMacros`, `IncludeStyle` and `AllowedTypes`, with the same meaning they have in other checks.

### 9.7 Use the standard namespace for check modules
Usually use `clang::tidy::<module>`. The `llvm` module uses `clang::tidy::llvm_check`.

### 9.8 Be consistent with existing naming conventions [Nit]
Match the prefixes, suffixes and naming patterns established in the codebase.

### 9.9 Name things semantically [Nit]
Functions should be imperative verb phrases. Enums that discriminate a union or subclass get a `Kind` suffix. Names should say what the value is, for example `SpellingLoc` rather than `ConfigLoc`. Case style is checked by CI.

### 9.10 Check for direct MISRA or AUTOSAR references
The [Contributing guide](https://clang.llvm.org/extra/clang-tidy/Contributing.html) excludes checks that directly reference MISRA or AUTOSAR rules for licensing reasons. Generic checks that overlap with those rules are fine if they don't claim to implement or link to them.

---

## 10. PR Discipline

### 10.1 Keep PRs small and focused
Each PR should contain one logical unit of work. Split unrelated changes, design discussions and risky removals into separate PRs, so that a revert stays small.

### 10.2 Don't include unrelated changes
This covers formatting churn, IDE whitespace edits, accidental edits to `ReleaseNotes.md`/`list.md` and entries lost in merge conflicts.

### 10.3 Follow the LLVM AI Tool Policy
The [LLVM AI Tool Policy](https://llvm.org/docs/AIToolPolicy.html) requires human review and accountability.
Authors must write PR descriptions themselves and disclose AI assistance in the description of an AI-assisted PR.
AI-generated or substantially AI-assisted PR comments must be clearly labeled and separate from human-written text.
This includes AI drafts edited by a person. Translation and proofreading that preserve the author's style are exceptions.
A human must review comments before publication.

Raise a specific policy concern only when there is concrete evidence, such as the author explicitly saying that the description was generated.
Do not use punctuation, verbosity, comments, formatting or test suffixes to infer AI use.
Review actual quality problems on their merits.

### 10.4 The PR title must match the actual changes
Update the title and description when the scope changes.

### 10.5 Use the `[clang-tidy]` prefix in PR titles [Nit]

### 10.6 Include the check name in the PR title when a single check is affected [Nit]

### 10.7 Prefer an imperative title [Nit]
Start with an action verb (Add, Fix, Update, Make).

### 10.8 Link PRs to related issues [Nit]
Use a closing keyword such as "Fixes #XXXX" only when the change resolves that issue.

### 10.9 Provide a high-level overview for complex changes

### 10.10 Create follow-up issues for deferred work
Consider a FIXME and tracking issue for deferred work that is likely to get lost.

### 10.11 Follow the revert policy
Relanded patches must describe what was wrong and how it was fixed.

---

## 11. Design Principles

### 11.1 False negatives are preferable to false positives
When a check cannot be perfectly accurate, it is better to miss some true positives than to report incorrect warnings.

### 11.2 Consider making behavior configurable via options
When behavior might not be universally desired, put it behind an option. Equally, question options that nobody would turn off.

### 11.3 Check option defaults and storage lifetimes
Choose conservative defaults and verify `storeOptions` and documentation for new options.
[OptionsView::get](https://github.com/llvm/llvm-project/blob/main/clang-tools-extra/clang-tidy/ClangTidyCheck.cpp) returns a view into the options map for a configured string, or the supplied default when the key is absent.
`utils::options::parseStringList` returns views into its input.
Configured values and static string literals normally outlive those views.
A temporary `std::string` used as a default can leave dangling views when the option is absent.
Trace both paths before flagging a lifetime issue.

### 11.4 Prefer a single multi-level option over multiple booleans
Consolidate related booleans into an option with enumerated levels.

### 11.5 Be cautious with warnings in macro contexts
Macro expansions can produce confusing diagnostics. Consider suppressing them by default.

### 11.6 Verify that fix-its produce correct output
Fixes that produce code that doesn't compile, or that changes meaning, must be caught.

### 11.7 Use `--enable-check-profile` for performance claims
Ask for check-specific profile data rather than overall benchmarks.

### 11.8 Leave FIXME comments for temporary workarounds [Nit]

### 11.9 Add comments explaining non-obvious logic
Regex patterns, magic values and complex algorithms need inline explanation. Do not request comments for well-known C++ patterns, or for anything obvious to experienced LLVM developers.

### 11.10 Use type aliases for complex types [Nit]

### 11.11 Gather maintainer consensus before adding third-party config files
Adding `.editorconfig`, `.vscode/` and similar files requires broader agreement.

### 11.12 Avoid text duplication [Nit]
Reference existing descriptions instead of repeating them.

### 11.13 Use `.git-blame-ignore-revs` only for large-scale reformatting

### 11.14 Respect minimum version requirements
Check `LLVM_REQUIRED_CXX_STANDARD` and `LLVM_MINIMUM_PYTHON_VERSION` in the target revision's [LLVM CMake requirements](https://github.com/llvm/llvm-project/blob/main/llvm/CMakeLists.txt).
For example, the LLVM 24 development tree uses C++17 and requires Python 3.8 when tests or Sphinx are enabled.
The language being analyzed can have a different standard (5.4).

### 11.15 Add an assertion message when it clarifies the invariant [Nit]
For example, `assert(Ptr && "expected a bound declaration")`.

### 11.16 Use `[[maybe_unused]]` for assert-only values when needed [Nit]

### 11.17 Handle configuration errors with diagnostics
For invalid check options, prefer `configurationDiag()`.
Reserve `report_fatal_error` for truly unrecoverable failures.

### 11.18 Keep output deterministic
Pointer addresses and hash iteration order can vary between runs.
Sort by a stable semantic key or use `MapVector` or `SetVector` with deterministic insertion order.

---

## 12. New Check Checklist

### 12.1 Compare with `add_new_check.py`
The script generates a skeleton, registration, CMake entry, test, doc page, `list.md` entry and release note.
Use it to find missing pieces. The sample matcher, tests and wording are placeholders that authors should adapt.

### 12.2 Check the license header in new `.cpp`/`.h` files (6.26)

### 12.3 Include a summary and documentation link in new check headers
Follow the generated `///` summary (7.7) with a link to the check documentation.
```cpp
/// For the user-facing documentation see:
/// https://clang.llvm.org/extra/clang-tidy/checks/<module>/<check-name>.html
```
The link uses https and the module/check path.

### 12.4 Keep registration and build lists in alphabetical order [Nit]
Match the ordering of nearby `registerCheck` calls and `CMakeLists.txt` sources.
The documentation sorting test does not cover these files.

### 12.5 Check new dependencies in Bazel
Check whether `utils/bazel/llvm-project-overlay/clang-tools-extra/clang-tidy/BUILD.bazel` already covers each new dependency before requesting an update.

### 12.6 Write docs in Markdown and add a `list.md` entry (Section 6)

### 12.7 Store every option in `storeOptions`, and document it

### 12.8 Move checks instead of copying them
Check for duplicated implementations, stale references and broken aliases.
For a rename, consider `rename_check.py` and review compatibility, redirects and release notes (8.16).
