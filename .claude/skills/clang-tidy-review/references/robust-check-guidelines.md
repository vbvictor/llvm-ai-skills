# Making Your Check Robust

Use the [clang-tidy Contributing guide](https://clang.llvm.org/extra/clang-tidy/Contributing.html#making-your-check-robust) and the examples below to design counterexamples.
Choose cases that exercise changed logic.
The absence of a particular example is only a finding if it leaves a meaningful gap in coverage (review guidelines 5.22).

## Diagnostic behavior

- **Headers.** Try a matched construct in an included header, a header included from several places and a declaration split across files.
  Check the diagnostic location and which file a fix changes.
- **Macros.** Try complete and partial expansions, arguments, nested macros, `-D` and `#undef`.
  Check both ends of the edit range and whether modifying the definition would affect unrelated expansions.
- **Templates.** Compare uninstantiated templates, implicit and explicit instantiations, explicit specializations and parameter packs.
  Check for missing or duplicate warnings when a statement is shared between a template pattern and several instantiations (3.7).
- **Lambdas.** Try value, reference and init-captures (`[s2 = s]`), implicit capture fields, generic lambdas, explicit template parameters, constraints, attributes and omitted parameter lists.
- **Parentheses and implicit nodes.** Try `(x)`, `((x))`, `(*it).x`, `(*it)->x` and expressions with implicit casts, `MaterializeTemporaryExpr` or `ExprWithCleanups` between the bound node and its parent.
- **Qualified members.** For a non-static data member in a member function, compare `&(S::x)` with `&S::x`.
  Removing parentheses can create a pointer to member.
  Include anonymous unions and structs, static members and `this->` access.
- **Evaluation.** Check `decltype`, `sizeof`, `noexcept(...)` and requires-expressions separately from `static_assert` and `constexpr` initializers.
  In C, try `sizeof(int[++n])` with a valid array bound.
  In C++20 a closure type obtained via `using F = decltype([] { return 7; });` can be used later in `F{}()`.
- **Redeclarations.** Compare forward declarations with definitions, out-of-line members and parameters named in only one declaration.
- **Types.** Try typedefs and aliases (`using T = const int;`), `auto`, `decltype(auto)`, pointer and pointee constness, `nullptr_t`, different integer types, incomplete types and bit fields.
- **Names and overloads.** Test unrelated functions and members with the same name, shadowing, `using` declarations and overloaded operators.
- **Statements.** Consider labels, attributes, `if consteval`, `goto`, `[[noreturn]]` methods and statements before the first `case` in a `switch`.
- **Language modes and targets.** Try supported modes at feature boundaries, such as C23 `constexpr`, C++20 modules and C++26 name-independent declarations.
  Check relevant Windows and Linux differences when behavior depends on the target.

## Fix-its

- Compare the original and rewritten code with the same compiler flags.
  A successful compile can still hide a change in meaning.
- Check comments between tokens, multiline expressions, escaped newlines, token boundaries such as `return(x)` and the file's LF or CRLF line endings.
- Verify required includes and surrounding declarations.
  For example, removing `obsolete` from `extern int obsolete, preserved;` must keep `preserved`.
- Test ordinary fixes and fixes attached to notes with the appropriate flags (4.8, 5.13).
  Check that an unsafe transformation is omitted and unrelated text stays unchanged.

## Managing false positives

Prefer a missed diagnostic to a false positive when intent is ambiguous.
Consider explicit idioms such as a cast to `void` when they indicate intentional use.
Document supported ways to silence a diagnostic.
Recommend an option only when there are real use cases for both behaviors, with conservative defaults.
For a new check or a broad change, results from a large project such as LLVM can help assess warning quality and whether the fixed code compiles.
