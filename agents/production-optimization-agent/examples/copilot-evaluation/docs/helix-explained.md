# NeMo Helix: how instructions are proposed, tested, and selected

**This demo uses both an LLM and an algorithm.** The LLM proposes replacement
instruction text. Helix's genetic algorithm manages candidate generation and
selection. Fresh Copilot executions supply evidence; our Python checks determine
whether the behavior meets the task criteria. A separate script packages the
selected instructions for VS Code.

The changed “prompt” is an **agent workflow supplement**, not the engineer's study
request and not the model's weights. This is prompt optimization, not fine-tuning.

## What Helix provides, and what this example supplies

Helix supports evaluation and multiple optimization strategies. Its documented
configuration-tuning strategy includes numeric search and genetic prompt search.
This example uses the **local Helix 0.9.0 libraries** directly, with custom Copilot
and inference adapters; it does not deploy the Helix platform or use its registered
agent job workflow. See [Helix optimization](https://docs.nvidia.com/nemo-helix/v0.9/documentation/agents/optimize-agents).

| Part | Supplied by | Uses an LLM here? |
|---|---|---|
| Parent selection, mutation/crossover scheduling, ranking, search history | Helix genetic optimizer | The search logic itself does not. |
| Rewriting one parent or combining two parents into new Markdown | Our `ResponsesTransformer` adapter calling Sol | **Yes.** |
| Performing each engineering task | Copilot SDK, the model, and our MCP tools | **Yes**, for the agent's decisions; skill calculations are Python. |
| Scoring saved outputs and tool evidence | Helix evaluation SDK running our `EngineeringMetric` | **No.** This demo has no LLM judge. |
| Acceptance criteria and efficiency objective | Our demo code | No. Developers define these. |
| Writing the VS Code candidate agent | Our `configure_integration.py` script | No. It assembles Markdown files. |

Helix's evaluation SDK accepts tasks, runners, trials, and metrics, and persists
scores and reports. Domain criteria come from the selected metrics; Helix does
not inherently know correct compressor behavior.
[Helix agent evaluation](https://docs.nvidia.com/nemo-helix/v0.9/documentation/evaluate-models/agent-eval/).

## The actual loop

![Helix prompt search, LLM roles, code-based scoring, and separate VS Code packaging](helix-explained.svg)

The implementation is [optimize_workflow.py](../scripts/optimize_workflow.py):

1. **Define the change boundary.** Only `agent.workflow`, initially read from
   [tool-workflow.md](../tool-workflow.md), is searchable. The canonical agent,
   skills, model, test inputs, and grader remain fixed.
2. **Run a training baseline.** Fresh Copilot SDK sessions execute
   `missing-well-pressure` and `nominal`. The script collects decisions, tool
   statuses, failures, request counts, and token usage.
3. **Ask the LLM for candidates.** Helix calls our transformer. Its request includes
   the parent text, optimization objective, baseline execution summaries,
   constraints, and available feedback from evaluated parents. Sol returns a
   complete replacement Markdown supplement.
4. **Execute each candidate.** Our `CopilotEvaluator` writes a trial `workflow.md`
   and starts fresh Copilot SDK sessions on both training cases. A suggested
   improvement must work in execution; its wording alone earns no score.
5. **Score and select.** Helix receives the measured score and uses it for genetic
   selection. Mutations rewrite one parent; crossover asks the LLM to combine two.
   Elitism retains a strong candidate for the next population.
6. **Freeze, then validate.** The selected text is saved as
   `candidate-workflow.md`. Only then are four separate held-out cases run with
   both original and candidate instructions, twice each by default.

The prompt-writer and task-performing agent use the same model ID in this demo:
`openai/openai/gpt-6.2-sol`, hosted at NVIDIA's inference endpoint. They are
**separate calls with different jobs**. The transformer calls the Responses API
directly; the task agent uses Copilot SDK. Using different models would require
changing the adapter/configuration and validating the results.

## What “genetic algorithm” means here

A population is a small set of candidate instruction texts. Selection chooses
parents according to measured fitness; mutation and crossover create variations.
The LLM supplies the language edits, while the algorithm organizes the search.

The configured population is **3**, with **1 generation**, **1 elite**,
mutation rate **1.0**, crossover rate **0.5**, and tournament size **2**. The pinned
driver evaluates the initial population and final offspring population: **6 trial
evaluations**, including the original seed and an elite reevaluation. This does
not mean six distinct rewritten prompts. Two training cases per trial produce
12 agent executions, plus 2 baseline executions and 16 held-out executions.

The [saved provenance](../evidence/helix-optimization/optimizer-provenance.json)
identifies the selected text as `mutation-02`. It was one of the initial proposals,
which already received baseline execution evidence. Later feedback-driven
rewrites were tested; they were not necessarily better. The final result is a
selected candidate from this bounded search, not a proven global optimum.

## How “better” is decided

[evaluate.py](../scripts/evaluate.py) scores saved submissions and actual tool
evidence. It checks the structured engineering decision, expected skill coverage,
unchanged arguments, and recorded results against developer-defined criteria.
References use the same installed skill methods. This tests consistency and
workflow behavior; it is not independent validation of the physical model.

The default search score is defined in `score_runs()`:

```text
If any engineering/evidence check fails: score = 0
Otherwise:
  score = 1
        + 1 / (1 + mean logged MCP requests)
        + 1 / (1 + mean reported input tokens / 10,000)
        + 0.02 / (1 + mean blocked requests)
```

This rewards less unnecessary work while requiring all checks to pass. Complete
cases must still perform required calculations. Runtime is measured but is not
part of this objective. Token counts are not a billing calculation.

The transformer is instructed to avoid case names, answer keys, and hardcoded
answers, and to preserve engineering constraints. Those are instructions to an
LLM, not proof of compliance. Review and held-out tests remain necessary. The
grader does not comprehensively check free-text claims.

## What actually changed

| Original workflow | Selected workflow |
|---|---|
| Read skill documents as needed; screen candidates; submit. | Inspect completeness before screening. |
| Missing-input orchestration is implicit. | If required input is absent, ask for it; stop unchanged blocked retries. |
| Document-loading decisions are broad. | Read only documents needed to resolve requirements or interpretation. |
| Execute installed skills. | Explicitly preserve every required calculation for complete cases. |

See the [exact diff](../evidence/helix-optimization/workflow.diff) and
[selected text](../optimized-workflow.md).

Across the four held-out cases and two repetitions, both variants passed **8/8**.
Mean logged requests fell **8.00 → 3.88** and reported input tokens
**46,689.62 → 33,717.38**; actual skill calculations stayed **9.00 → 9.00**.
Elapsed time was **13.13 → 13.28 seconds**, so this experiment showed no speedup.
[Held-out report](../evidence/helix-optimization/COMPARISON.md).

The later CSV-based live-demo rehearsals reused the frozen candidate and have a
[separate report](../presentation/COMPARISON.md). The measured search used Copilot
SDK, not the VS Code UI. A different UI model or session context may behave
differently; a random seed does not make hosted LLM runs identical.

## How the candidate file gets into VS Code

These are separate operations, run from the example directory after the
[README setup](../README.md):

```bash
# Score one recorded UI/SDK run. No prompt rewrite or LLM judge.
.venv/bin/python scripts/evaluate.py YOUR_RUN_ID

# Run a new bounded search. Makes model calls; choose a new output directory.
.venv/bin/python scripts/optimize_workflow.py \
  --env-file /path/to/private.env --output optimization/my-experiment
.venv/bin/python scripts/report_optimization.py optimization/my-experiment \
  --output-dir reports/my-experiment

# After reviewing results, package that experiment's selected instructions.
.venv/bin/python scripts/configure_integration.py --candidate \
  --workflow optimization/my-experiment/candidate-workflow.md
```

`evaluate.py` does not trigger optimization. The current optimizer starts its own
controlled training runs; it does not automatically consume `YOUR_RUN_ID`.

The final command builds this file under the **repository root**:

```text
Canonical AGENT.md + selected workflow supplement + common study adapter
  → .github/agents/production-optimization-observed-candidate.agent.md
```

It does not run another LLM or modify the canonical `AGENT.md`/`SKILL.md`. For the
prepared candidate, use `--workflow optimized-workflow.md` instead. Reload VS Code,
select **production-optimization-observed-candidate**, keep the comparison model
fixed, and start a **fresh chat** with the README's study prompt. Merely labelling
a run `candidate` does not load these instructions.

## Why use Helix instead of asking an LLM to rewrite the prompt?

A rewrite is a hypothesis. This integration adds a repeatable candidate search,
execution-based scoring, and retained evidence for comparison. Developers still
provide representative tasks, meaningful checks, adapters, and release review.
An existing evaluation/search system could implement a similar process.

For Equinor, maintainers could use this process to propose changes to published
agent or skill instructions, validate broader regression suites, then release
reviewed changes through Git. Engineers would receive ordinary updated Markdown
packages; they need not run the optimizer themselves. This demo publishes neither
an upstream package nor a general-purpose engineering improvement automatically.
