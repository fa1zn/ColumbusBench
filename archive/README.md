# Research code archive

These are selected original Python files preserved for inspection. Their paths are relative to the research workspace. **Do not run them as setup scripts.** Some perform work on import, write files or submit paid requests. Historical caps in the files describe individual experiments.

| Part of the experiment | Files |
| --- | --- |
| AWS requests and checks | [batch](batch.py), [initial runs](wave_run.py), [file checks](rounds.py), [revised prompts](repair40.py), [clarification run](clarify/run.py) |
| Google models via OpenRouter | [runner](google/run.py), [grading](google/grade.py), [score aggregation](google/publish.py) |
| Follow-up experiment | [eligibility](retry/plan.py), [AWS](retry/bedrock.py), [OpenRouter](retry/googlebatch.py), [grading](retry/grade.py), [aggregation](retry/comparison/subset.py) |

The archive is not a self-contained inference environment. Credentials, private configuration, provider logs, raw model outputs, third-party task files, simulator images and some workspace-specific helpers are excluded. This snapshot does not independently reproduce judgment calls or regrade raw submissions.

For a runnable entry point, use [score.py](../score.py). It recalculates both sets of results using recorded decisions. It has no dependency on this archive.
