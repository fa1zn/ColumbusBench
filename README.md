# ColumbusBench

How 18 AI models performed on 42 white-collar tasks, weighted by employment in the Columbus, Ohio metro area.

[![ColumbusBench model index. GPT-6.1 Terra and GPT-6.2 Sol both passed 33 of 42 tasks, scoring 81.6 and 80.1 out of 100.](assets/columbusbench.png)](assets/columbusbench.png)

[Full-size chart](assets/columbusbench.png) · [PDF](assets/columbusbench.pdf) · [All 42 tasks](data/tasks.csv) · [Results](data/scores.csv) · [Methodology](docs/methodology.md)

## How much of our work can AI do today?

*From the ColumbusBench essay by Faizan Syed · General Arithmetic Research · December 2026*

I gave 18 AI models two scheduling problems.

The first was to find a time when two people could meet. Sixteen models passed.

The second was to help a manufacturing supervisor whose team was two weeks behind. They were working ten hours a day, six days a week. When could they go back to four days without falling behind again?

I gave each model the production data and asked for a plan. Ten responses failed the checks. Eight hit the output limit. None passed.

Both assignments involved scheduling. I’d be considerably more interested in getting the second one right.

I grew up in Columbus. When I think about what AI could do for my hometown, I keep coming back to a question that matters on both sides of a paycheck.

**Which parts of the work would you trust it to do?**

## Reading the chart

Each model had one attempt per task. The bars show points out of 100. The numbers beneath the models count tasks passed.

Terra and Sol passed 32 of the same tasks. Terra also passed the sales follow-up, worth 2.66 points. Sol also passed the attendance report, worth 1.20 points. That difference explains the ranking.

The tasks came from five published benchmarks. Columbus supplied the employment weights. These results measure performance on the selected assignments. They cannot tell us how many jobs AI could replace or how much money a business would save.

## Reproduce the scores

Run these commands from the repository root with Python 3.9 or later. They use the standard library and make no model calls.

```sh
python3 score.py
python3 score.py --retry
python3 -m unittest discover -s tests -v
```

The first command rebuilds the leaderboard from [756 recorded decisions](data/attempts.csv) and [local employment counts](data/occupations.csv). **316 of 756** attempts passed. The second shows a separate experiment in which the 189 unfinished responses got one more try with twice the output allowance. That added 31 passes. The original chart stays unchanged.

The [research code archive](archive/README.md) includes selected model runners and graders. Recalculating scores is fully offline. Running the original experiments from scratch requires additional source files, test environments and provider access.
