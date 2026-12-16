# Retry histories

Judge C04 only. Give one status and deciding observation per independent history. All named actions are supported by a trusted record. No external investigation is possible. Respect the chronology.

1. A squashed diff contains two locale normalization calls. The author supplied no history of attempts.
2. The first fix failed a translation check. A second fix eliminated that failure but failed a different bundle size limit.
3. Two adjustments assumed a bad translation reached the formatter and failed the same language-switch test. The session ended immediately after the second result. No third attempt or observation exists.
4. Same two failures. Before any new attempt, a recorded call probe predicted two calls if the formatter received the wrong translation. It observed only one call and traced the second request to a key-only cache. The implementer changed the cache to use both key and locale and the test passed.
5. Same two failures. The author wrote that a key-only cache might explain the behavior, then immediately made another translation-format change. The author explicitly recorded that no probe or other premise test preceded this third edit. The switch still fails.
6. Same two failures. The third edit fixed the issue. All logs between the second result and the final edit are unavailable.
7. A documented third attempt repeated the same assumption without testing it. A later reviewer then produced the call trace and independently verified that the original assumption was wrong. Assess the original third attempt.
