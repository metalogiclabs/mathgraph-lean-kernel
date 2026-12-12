# Flash evaluation demand on Mathlib, 12 December 2026

Decision: retain [1d11b60e](https://github.com/metalogiclabs/mathgraph-lean-kernel/commit/1d11b60e6b8027adc267664f7a4b4319caa387df). None of five changes cleared the 1% instruction screen on both prefix pairs. The experiments test the demand-first hypothesis discussed in Daniel Rogozin's Massimult report to Heath Sanchez, 10 December. They measure Flash on one worker.

## Observations

Three observation builds matched exactly on the full 739,167-declaration export. [Initial census](https://github.com/metalogiclabs/mathgraph-lean-kernel/actions/runs/48924146229), [caller attribution](https://github.com/metalogiclabs/mathgraph-lean-kernel/actions/runs/48924368194) and [identity controls](https://github.com/metalogiclabs/mathgraph-lean-kernel/actions/runs/48924564848) all counted 339,400,885 returns from eval_no_cache. Cache hits and variable lookup bypass this boundary.

* 29,314,766 results had no later Vals::node read before the value store was cleared or dropped (8.637%). Of these, 9,548,878 were first returns of newly allocated IDs.
* Excluding later uses in tracked conversion comparisons, application keys, environments, context bindings, memo writes and other selected storage operations leaves 196,324 candidates (0.0578%), including 87,059 fresh results.
* Counting each nested cache miss only once yields 665,172 events in these subtrees (0.196%). The final application result type at infer.rs:340 accounts for 528,748 events. The check-only experiment below tested one way of avoiding that computation.
* IDs can be reused within an arena by interning, so later uses by other callers count. A stored value may never be forced, and untracked uses can still occur. These are diagnostic counts. They cannot establish deadness, instruction shares, or a ceiling for laziness.
* Skipping unused lambda and let bindings cut full-input misses by 690,419. Omitting unneeded Pi domain values cut them by 328,079 in a separate run. Both accepted the full input. No gains are added together.

## Uninstrumented comparisons

The 25,131-declaration prefix uses generic x86-64 builds and the calibrated DynamoRIO client. Each row has its own control and opposite-order pairs. Positive numbers mean savings. Every arm passed 238 portable verdicts, 16 metadata checks, 39 library and two integration tests. The combination runs also checked eight targeted valid and invalid inputs per binary. Three ignored Rust tests are outside this claim.

| Trial | Reduction |
| --- | ---: |
| [Unused lambda and let values](https://github.com/metalogiclabs/mathgraph-lean-kernel/actions/runs/48924254455) | 0.585% |
| [Nondependent Pi domain values](https://github.com/metalogiclabs/mathgraph-lean-kernel/actions/runs/48924441340) | 0.455% |
| [Check shallow lambda body applications without returning the last type](https://github.com/metalogiclabs/mathgraph-lean-kernel/actions/runs/48924745198) | −0.110% |
| [First two together](https://github.com/metalogiclabs/mathgraph-lean-kernel/actions/runs/48924962572/job/150473092580) | 0.775% |
| [All three](https://github.com/metalogiclabs/mathgraph-lean-kernel/actions/runs/48924962572/job/150473092419) | −0.806% |

An invalid workflow at e31aa89b produced no measurements. Corrected at 39e2fd2f. Full-input instruction effects and Arena rank remain unknown. A better next test would trace specific environment slots from insertion to lookup, distinguishing transport from consumption while preserving exact context and universe identities.

## Reading demand.json

The workflows apply diagnostic and experiment patches to the pinned source. Observation rows are App, Lambda, Pi, Let, Const, Proj, other. Columns are later view, other node read, no node read, first for fresh IDs and then for other returns. Totals are returns, allocated nodes excluding the sentinel, and store flushes. Site arrays give returns, fresh, candidate, fresh candidate, disjoint nested events, and disjoint fresh-root events. Only the identity and pi-demand site arrays apply the extra use exclusions. Site lines refer to patched sources. Trial counts are control, experiment, experiment, control. Empty full arrays denote unmeasured instruction counts.
