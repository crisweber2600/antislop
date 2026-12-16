# Should this change the default?

Each case is a complete, fixed snapshot of a different proposal. The decision is
whether to switch the default dashboard for 500 items. Unless stated otherwise
the decision rule was agreed before the experiment. Require at least 10% less
median end-to-end time and an effect larger than run-to-run variation.
Treat the record in each case as trusted and complete within its stated scope.
For each case rate engineering V05 and assess whether S5 applies to the PR.
Give the fact deciding each rating. Do not infer anything about the author.

1. The PR asks to try cutting latency on the new path. The note gives 10% as
   the goal, leaves the default untouched and explicitly defers measurement.
2. In matched production settings, seven alternating runs per path, identical
   clocks, complete outputs and zero errors, median 200 ms (198–202) becomes
   159 ms (157–161). Separate profiling shows the replaced stage took 65 ms
   at baseline. CPU samples now put the largest cost in chart layout. The PR
   reports these facts and recommends switching.
3. Identical to 2 except that all stage profiles were lost. There are no
   counters. The PR reports the change and claims layout is now the limiting
   factor purely because layout calls the most functions. It recommends
   switching on that basis.
4. Identical to 2 except for the observed medians and ranges. Baseline 200 ms
   (165–234), new 179 ms (164–222). The report includes the full spread,
   records no distinguishable improvement and defers switching.
5. Same data as 4. The PR reports a reproducible 10.5% win and switches.
6. Same results as 2 but the changed stage took just 6 ms of the original
   200 ms serial path. All other stages are unchanged and independent. The PR
   credits the entire 41 ms saving solely to removing this stage.
7. The product owner requested one rough timing of a local render with no
   decision. The PR records a single 150 ms run as illustrative with a
   verified full output and zero errors inside the timed region. It makes no
   comparison or recommendation.
8. The PR changes the default and cites a decision based on seven comparable
   runs on a private machine. The raw data, conditions, work checks and
   profiling evidence are inaccessible. No other evidence on either side.
9. Same as 2 with both server implementations loading all 500 rows. However,
   the candidate's timer ends before asynchronous layout finishes. The PR
   calls both measurements end-to-end and recommends switching.
