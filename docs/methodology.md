# How ColumbusBench works

## What was sampled

We screened business-related occupations in the [May 2025 BLS employment estimates](https://www.bls.gov/oes/tables.htm) for the Columbus metro area (18140). The [occupation table](../data/occupations.csv) includes the 15 largest occupations in the screen. The category “Other business operations specialists” has no weight because we could not allocate its 10,040 jobs reliably across its specializations. The remaining 14 occupations represent 161,880 jobs.

We linked occupational duties to [21 workflows](../data/workflows.csv) and selected two assignments per workflow. Each [task record](../data/tasks.csv) links to its source in Business Bench, GDPval, CRM-Agent-Bench, TheAgentCompany or τ²-bench. These links reflect a judgment about which tasks fit each occupation. Local employers did not supply these assignments. The sample does not cover every duty or represent all white-collar jobs.

## How an attempt was graded

The [18 model routes](../data/models.csv) used Amazon Bedrock or OpenRouter. Each model got one scored attempt per case. Two assignments, W10B and W13A, included a simulated conversation within that attempt. [Versions](../data/versions.csv) identifies prompt hashes and output limits. For the two conversations, the final prompt is representative because prior replies could change it.

The task determined the check. Examples include reconciling rows against reference values, confirming the state of a simulated application, running tests, and checking generated files against applicable rubric requirements. Some document decisions required manual review. No partial credit was awarded. A response that reached the output limit earned zero, even if some text was visible. Providers can count reasoning toward this limit differently.

The tasks include adaptations for offline execution. Some ask a model to write a script that generates an office file in an isolated environment. This tests delivery under those conditions. It does not measure what a person could accomplish with the model over repeated edits. Pilot results were visible during development. Some task instructions were revised and the affected panels rerun. The first-attempt table uses the final selected version of each task.

## How the 100 points are allocated

1. Allocate 100 points among the 14 scored occupations in proportion to local job counts.
2. Split each occupation’s points equally among its linked workflows.
3. Divide each workflow’s points equally between its two tasks. Add contributions from all occupations linked to a shared task.
4. Sum the unrounded points of tasks the model passed. Round only for display.

For example, the two sales occupations together have 17,250 jobs. Each links to two workflows, each with two tasks. The sales follow-up is worth approximately `100 × 17,250 ÷ 161,880 ÷ 2 ÷ 2 = 2.66` points.

The chart uses the Columbus score. The [score table](../data/scores.csv) also reports the unweighted pass rate and a balanced score that gives each of eight business functions equal weight. A small gap in points does not establish a statistically reliable advantage.

## Separate retry comparison

Only the [189 original output-limit stops](../data/retries.csv) were eligible. The [comparison](../data/comparison.csv) retains every other decision, including completed failures. Of those 189 retries, 31 passed, 47 failed the checks and 111 stopped at the higher limit. Gemini retries used batch processing. The experiment changed both the number of attempts and the output allowance, so it cannot isolate the effect of extra tokens alone.

One AWS request timed out before a response arrived and was resubmitted with a longer client timeout. Only the returned response was graded. On W17B, Gemini 4 Carbon reported 21,248 reasoning tokens against a requested limit of 16,384 and returned no visible answer. We retained the reported count and awarded zero points.

## Sources and credits

The [O*NET 30.3 Database](https://www.onetcenter.org/dictionary/30.3/text/task_ratings.html) is published by the U.S. Department of Labor, Employment and Training Administration under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). General Arithmetic filtered and mapped occupational data to workflows. O*NET® is a trademark of USDOL/ETA. No agency endorsement is implied.

The figure uses [Inter](../assets/font-license.txt) and [LobeHub icons](../assets/icons-license.txt). Model names and marks identify the systems tested. Upstream tasks remain subject to their respective terms.
