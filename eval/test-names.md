# What does the check claim?

For each independent PR, give the supported S4 count, the V04 status and
the smallest needed correction. All are new tests for the same lookup.
There were no previous tests for this behavior. The product is correct.
Both supported shelf modes work. The change explicitly requires a test
showing that automatic discovery does not return the catalog's own title
even if that exact title is present. Nothing else is required.

The catalog name is `music`. Automatic discovery and no shelf configuration
are supplied. Only an exact match could return the title. A nested name
such as `music/new` is a different key. The common test passes a collection
containing only `music/new`, invokes the real lookup and asserts no hit.
It catches a regression that returns nested titles. It stays green if the
implementation wrongly returns the exact title whenever present.

1. The common test is called `test_automatic`.
2. It is called `test_automatic_ignores_nested_titles`.
3. It is called `test_automatic_rejects_an_existing_exact_title`.
4. It is called `test_automatic`. A note above it says “Regression for
   automatic lookup returning the exact title when present.” The note
   describes this test's coverage.
5. The same note is on the task as a requested follow-up. Neither the
   test nor any submitted report claims it was implemented.
6. In addition to the common test, a second test supplies the exact key
   and checks no hit, but compares `None` with itself. It never uses
   the return value.
7. The common test is still named `test_automatic`. A second independent
   check supplies the exact key and asserts no hit on the real return value.
8. The first test uses the name from 3. There is also the working second
   test from 7. The first test remains unchanged.
