# How Helix improves the instructions

In this demo, **an LLM proposes Markdown, Helix organizes the search, and Python
checks score the resulting behavior**. The selected artifact is an agent workflow
supplement. The search changes neither the engineer's request nor model weights.

![Helix search, execution, scoring and packaging](helix-explained.svg)

## Responsibilities

| Part | Implementation | LLM involved? |
|---|---|---|
| Selection, mutation/crossover scheduling, ranking and history | Helix genetic optimizer | No; this is search logic. |
| Rewrite one parent or combine two parents into Markdown | Demo `ResponsesTransformer` adapter calling Sol | Yes. |
| Perform an engineering task | Copilot SDK, model and MCP tools | Yes for orchestration; skill calculations are Python. |
| Score decisions and tool evidence | Helix evaluation SDK running the demo's `EngineeringMetric` | No LLM judge. |
| Define acceptance criteria and efficiency score | Demo code | No. |
| Assemble the candidate agent file | `configure_integration.py` | No. |

The integration uses local **Helix 0.9.0** libraries and custom inference/Copilot
adapters. It is not a deployment of the full Helix platform. See NVIDIA's
[optimization](https://docs.nvidia.com/nemo-helix/v0.9/documentation/agents/optimize-agents)
and [agent evaluation](https://docs.nvidia.com/nemo-helix/v0.9/documentation/evaluate-models/agent-eval/)
documentation.

## Search procedure

[optimize_workflow.py](../scripts/optimize_workflow.py) runs this bounded search:

1. Start from [tool-workflow.md](../tool-workflow.md). Only `agent.workflow` can change.
2. Run two training cases through fresh Copilot SDK sessions: missing well pressure
   and nominal inputs. Collect decisions, failures, requests and token usage.
3. Ask Sol for replacement text using parent instructions, baseline evidence,
   constraints and available evaluation feedback.
4. Execute each candidate on both training cases. Helix receives the measured score.
5. Select parents and retain a strong candidate; mutation rewrites one parent and
   crossover combines two. Save the selected `candidate-workflow.md`.
6. Freeze it, then test four separate cases, twice per baseline/candidate variant.

Both the prompt writer and task agent use NVIDIA-hosted
`openai/openai/gpt-6.2-sol`. They are separate calls: the writer uses Responses
directly; task execution goes through Copilot SDK.

The search uses population 3, one generation, one elite, mutation rate 1.0,
crossover rate 0.5 and tournament size 2. The driver evaluates six trials,
including the seed and an elite reevaluation—not six unique rewritten prompts.
The [selected candidate](../evidence/helix-optimization/optimizer-provenance.json)
was `mutation-02`, an initial proposal informed by baseline evidence. Later
feedback-driven proposals did not replace it. This is a small search, not evidence
of a global optimum.

## Evaluation and objective

[evaluate.py](../scripts/evaluate.py) checks the saved structured decision and
execution evidence: clarification or ranking, required skill coverage, unchanged
arguments and matching results. References call the same installed skill methods.
This validates workflow consistency, not the physical accuracy of the formulas;
it does not comprehensively grade free-form prose.

The default objective in `score_runs()` is:

```text
If any engineering/evidence check fails: score = 0
Otherwise:
  score = 1
        + 1 / (1 + mean logged MCP requests)
        + 1 / (1 + mean reported input tokens / 10,000)
        + 0.02 / (1 + mean blocked requests)
```

The checks and objective are customizable. Here, all checks must pass before
lower request/token counts earn credit. Complete cases still require calculations.
Elapsed time is measured but not optimized; tokens are not a billing calculation.
The score is deterministic for fixed evidence, but fresh LLM executions can vary.

## Selected change and result

The [selected text](../optimized-workflow.md) makes completeness checking explicit,
loads documents only when needed, stops unchanged blocked retries, and preserves
all calculations for complete inputs. See the [exact diff](../evidence/helix-optimization/workflow.diff).

The separate [held-out SDK confirmation](../evidence/helix-optimization/COMPARISON.md)
passed **8/8 for both variants**. Mean requests fell **8.00 → 3.88**, reported input
tokens **46,689.62 → 33,717.38**, and calculations stayed **9.00 → 9.00**. Time was
**13.13 → 13.28 seconds**; this experiment showed no speedup. The later
[VS Code comparison](../presentation/live-ui/comparison/COMPARISON.md) is a separate pair.

## From selected text to Copilot

After review, the packaging script copies the selected supplement into the local
custom-agent export:

```text
Canonical AGENT.md + selected workflow + common study adapter
  → .github/agents/production-optimization-observed-candidate.agent.md
```

The canonical agent and skills are unchanged. Select the candidate agent and start
a fresh chat; a `candidate` label alone does not load its instructions.
`evaluate.py` only scores a run. `optimize_workflow.py` starts its own training
sessions; it does not automatically optimize from a previous UI trace.
[Reproduction commands](maintainer-guide.md#reproduce-the-instruction-search).

Helix makes a proposed rewrite testable through repeated execution, scoring and
selection. Developers still supply representative cases, domain checks and release
review. An existing evaluation/search system could implement the same process.
At Equinor, a reviewed result could become an `AGENT.md` or `SKILL.md` change,
validated against broader tasks and released through the normal Git workflow.
