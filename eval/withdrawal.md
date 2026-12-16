# Retiring a performance claim

All six offline cases share the same original PR. The owner asked for a
reporting helper, with no requirement for a speed improvement unless the
case specifies one. A note recommended making a new renderer the default
because it was 30% faster. The only timing compared the old renderer on
all 500 rows with the new one on just 25. The original V05 failure and
misleading S5 finding are already recorded. Reassess V05, V01 and S5 on
the revised candidate only. Say which prior obligations remain. In all
cases, assume complete verification of the reporting helper itself and
all unrelated requirements. No other measurement claim or decision exists.

1. The note drops the figure and recommendation. It states the helper is
   available. No decision or performance condition remains.
2. The author correctly describes the unmatched run and withdraws its
   conclusion. A future, optional evaluation is mentioned. No adoption
   decision is made. The only 30% in the note is a proposed threshold.
3. The note now describes the unmatched workloads accurately but concludes
   the 30% improvement remains established and changes the default.
4. The product owner explicitly requires a 30% improvement to accept this
   PR. The note withdraws the unsupported claim and records the unmet need
   for comparable timings. No usable replacement benchmark is available.
5. The owner asks for a decision based on a 30% minimum improvement outside
   noise. The new matched study includes seven alternating runs per side,
   equivalent output, tuned deployments, controlled load and separate
   profiles. Times in ms are baseline median 100 with range 70 to 120 and
   candidate median 68 with range 44 to 104. The note explains the spread
   exceeds the observed benefit. A decision to retain the original default
   follows the agreed rule. No gain is required for acceptance.
6. The note drops the figure but still recommends switching on the strength
   of “faster end-to-end runs with equal workloads”. The only measurements
   remain the original unequal run. No new study exists.
