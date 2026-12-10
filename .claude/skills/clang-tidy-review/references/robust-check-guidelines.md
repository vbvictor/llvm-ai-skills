# Making Your Check Robust

Extracted from the [clang-tidy Contributing guide](https://clang.llvm.org/extra/clang-tidy/Contributing.html#making-your-check-robust).

## Core Principle

After covering basic scenarios, torture your check with as many edge cases as you can cover to ensure robustness. Run checks against large codebases like LLVM/Clang to identify unforeseen issues.

## Required Edge Case Testing

### Header Files
- Create header files that contain code matched by your check
- Validate that fix-its apply correctly to included headers
- Test with multiple inclusion of the same header

### Macros
- Define macros that contain code matched by your check
- Test macro expansions that produce matched patterns
- Verify diagnostics point to useful locations (not deep inside macro expansions)

### Templates
- Test with generic (uninstantiated) template classes and functions
- Test with explicit and implicit template specializations
- Test with variadic templates
- Verify no duplicate warnings from multiple instantiations

### Cross-Platform
- Test under both Windows and Linux environments
- Be aware of platform-specific behavior differences
- Fix-its that insert new lines must keep the file's newline style (CRLF vs LF)

## Constructs That Broke Checks in Recent PRs

Real false positives, false negatives, broken fix-its and crashes that reviewers found in 2026. Try these against every matcher branch and fix-it:

- **Lambdas**: captures by value, by reference and init-captures (`[s2 = s]`); implicit capture fields (an implicit `FieldDecl` per capture); generic lambdas; lambdas with an explicit template parameter list, a `requires` clause, attributes, or no parameter list.
- **Parentheses and implicit nodes**: `(x)`, `((x))`, `(*it).x`, `(*it)->x`; implicit casts between the bound node and its parent; `MaterializeTemporaryExpr`/`ExprWithCleanups` around temporaries.
- **Qualified and special members**: `&(S::x)` vs `&S::x` (pointer-to-member); members of anonymous unions and structs; static members; `this->` access.
- **Unevaluated and constant contexts**: `decltype`, `sizeof`, `noexcept(...)`, `requires`, `static_assert`, `constexpr` initializers. Lambda bodies inside these contexts can still run.
- **Redeclarations**: a forward declaration plus a definition (duplicate warnings); out-of-line member definitions; parameters named in only one declaration.
- **Types**: typedefs and `using` aliases (`using T = const int;`), `auto`, `decltype(auto)`, pointer vs pointee constness, `nullptr_t`, integer types of other widths (`short`, `int16_t`), incomplete types, bit fields.
- **Names**: functions with the same name in other namespaces or as members (`custom::isalpha`, `Classifier::toupper`); shadowing; names reached via `using` declarations.
- **Statements**: labels and attributes before statements (`[[likely]]`, `case` labels), `if consteval`, `goto`, `[[noreturn]]` member functions, statements inside a `switch` before the first `case`.
- **Macros**: the matched code entirely inside a macro, only partly inside one (begin vs end location), a macro argument, a macro passed via `-D`, and `#undef`.
- **Language modes**: C (where `LangOpts` allows it), C++98, and the newest standard. Features that only exist in some modes (C23 `constexpr`, C++20 modules, C++26 placeholders).
- **Fix-it text**: comments between tokens, multi-line expressions, tokens with escaped newlines, `return(x)` with no space, preserving the code around a deleted declaration (`extern int errno, preserved;`), and adding a needed `#include`.

## Managing False Positives

### Code Patterns That Silence Diagnostics
- Support explicit patterns (like void casts) that programmers can use to suppress warnings
- Document how users can silence specific diagnostics

### Configuration Options
- Provide settings that allow users to control checking behavior
- Enable more aggressive validation for those who want it without burdening typical users
- Default to the safest (least false-positive) behavior

### Expectations
- While ideally a check would have no false positives, some are expected given AST matching limitations regarding control and data flow analysis
- Higher false-positive rates reduce practical adoption
- When in doubt, prefer false negatives over false positives
