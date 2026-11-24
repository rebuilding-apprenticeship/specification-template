# Decomposition plan: <feature>

## Parts

<!-- 3 to 6 parts, in implementation order. Each part's full spec is parts/part-N.md, and its
acceptance tests are named after it (acceptance/test_partN_*.py or acceptance/partN*.test.ts). -->

| Part | Spec | What it delivers | Interface it provides to the next part | Depends on | Can run in parallel with |
|---|---|---|---|---|---|
| 1 | parts/part-1.md | | | — | |
| 2 | parts/part-2.md | | | 1 | |
| 3 | parts/part-3.md | | | | |

## Order and why

## Dependency diagram

<!-- A Mermaid graph or ASCII boxes and arrows. -->

## Rules every part shares

<!-- Rules several parts rely on (rounding, rate lock), stated once here and referenced from the parts. -->
