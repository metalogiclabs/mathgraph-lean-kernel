# Flash on December Arena Mathlib

[Candidate 1d11b60e](https://github.com/metalogiclabs/mathgraph-lean-kernel/commit/1d11b60e6b8027adc267664f7a4b4319caa387df) has source tree f3b566fb05a44f8f2661cc0f2368d408b5855c57. Its changes build on the attributed November release and the inference environment work in 1a284c5f. It shares selected application prefixes through existing inference checks, carries projected environments into closures, avoids extending closed codomains, and scales cache allocation to checker lifetime.

## Full Mathlib

All three counted executions checked all 739,167 declarations on the same 6,326,141,213 bytes. Each used a separately identified generic build on a hosted runner and passed three exact loop controls. Counts include shared libraries and use the pinned DynamoRIO basic-block diagnostic. The estimates differ from hardware retired instructions, including in treatment of repeated string operations. Each row is a single execution.

| Build | Workers | Software instructions | Reduction from release |
| --- | ---: | ---: | ---: |
| [bc704eeb](https://github.com/metalogiclabs/mathgraph-lean-kernel/actions/runs/48917439122/job/150447868591) | 2 | 550,864,798,383 | — |
| [39868033](https://github.com/metalogiclabs/mathgraph-lean-kernel/actions/runs/48917439122/job/150447868092) | 1 | 482,225,669,791 | 12.46% |
| [Shared prefixes](https://github.com/metalogiclabs/mathgraph-lean-kernel/actions/runs/48918247820/job/150450604337) | 1 | 476,203,273,677 | 13.55% |

The first comparison changes code and worker count together. Holding the configuration at one worker, shared prefixes saved another 1.25%. Arena revision 0702640f reports 524,077,925,680 hardware instructions for MathGraph and 339,644,750,994 for Alien. First place requires a reduction exceeding 35.19% on that boundary. The candidate has no official score.

## Qualification and limits

The exact shared-prefix source passed the 238 portable verdicts, 16 metadata controls, 39 library tests and two integration tests with both generic and [native](https://github.com/metalogiclabs/mathgraph-lean-kernel/actions/runs/48920136930) builds. Three ignored tests are excluded. The native executable accepted Mathlib with one and two workers in 165.64 and 96.10 seconds respectively on the same host. Nine other large exports remain unverified on this source. The 30 either-outcome cases are outside the scored suite.

The earlier fa9b26b1 source tree matched 247 of 248 scored outcomes across runner-native builds. The Navier–Stokes/Euler preparation timed out before checker invocation. Cedar passed after the Bash correction. The earlier tree's results do not carry over to the shared-prefix change.

## Decisions

- The [same-host two-worker comparison](https://github.com/metalogiclabs/mathgraph-lean-kernel/actions/runs/48917527912) averaged 67.195 s for the release, 72.50 s for the earlier 128 MiB candidate and 68.41 s for its 36 MiB variant. The 128 MiB change increased elapsed time and peak memory. No practical speedup is established.
- [Alternating prefix screen](https://github.com/metalogiclabs/mathgraph-lean-kernel/actions/runs/48917669770) on 25,131 declarations favored shared inference by 1.58%. Fixed-level reuse saved only 0.16%. The 36 and 512 MiB settings both cost more instructions than 128 MiB.
- The [full earlier profile](https://github.com/metalogiclabs/mathgraph-lean-kernel/actions/runs/48918416781) attributed 28.64% to eval_no_cache including inlined work, 10.49% to infer_app_v, 9.86% to prune_env_cold and 5.45% to intern_frame. These exclusive shares cannot be transferred to the later executable without measurement.
- [Evaluator screen](https://github.com/metalogiclabs/mathgraph-lean-kernel/actions/runs/48919471502) found only 0.39% additional prefix savings for left-prefix memoization. Short right-chain caching raised work about 3.54% on its own and 4.43% in combination. Neither is included.
- The next useful experiment is to measure how often application evaluation rebuilds the same prefix under different projected environments, separating genuinely different bindings from irrelevant context. Any reuse must preserve exact argument identity, level substitutions, declaration scope and checking obligations. Require a material reduction on full Mathlib before submission.

The adjacent measurements file preserves selected job output and SHA-256 identifiers. Workflows at the cited commits bind the inputs, build flags, counter and source. No release descriptor was updated.
