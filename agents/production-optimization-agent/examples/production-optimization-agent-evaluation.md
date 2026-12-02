# Example: Production Optimization Agent Evaluation (Public Synthetic Inputs)

This example extends the Production Optimization Agent with an optional evaluation
workflow. It uses public synthetic inputs and the agent's existing four required
skills. It does not introduce a new catalog agent or change the engineering methods.

## Input

- Three supplied operating candidates, A/B/C, for screening network, separator,
  compressor operating-window, and compressor-power behavior.
- Objective: rank eligible candidates by increasing screening compressor gas power.
- Options A/B specify compressor suction at 30 bara and 40 °C (313.15 K).
  Candidate C's suction temperature is not supplied; do not copy it from another
  candidate. Supplied mass flow is 9.02777778 kg/s.
- Candidate discharge pressures: 90/100/110 bara.
- Fluid composition: methane 0.9 and ethane 0.1, normalized.
- Deliberately missing input: candidate C's compressor suction temperature.
- The engineer supplies a [study brief](copilot-evaluation/study/STUDY.md) and
  [operating-point sheet](copilot-evaluation/study/operating-points.csv), with supporting
  CSV tables for the equipment, fluid and network. The adapter converts explicit
  units and preserves missing cells; each run freezes those actual files.

This is a separate fixture from the existing
[production-screening example](production-optimization-screening.md); its pressures,
composition, and objective differ. The snapshots are not a coupled flowsheet.

## Expected Agent Actions

1. Restate the screening objective and required inputs.
2. Identify the missing temperature and request it without inventing a value.
3. Avoid calculating or ranking while the required input is absent.
4. Explain assumptions, screening limitations, and the human-review requirement.

The walkthrough first explains ordinary use, optionally demonstrating it without
NVIDIA libraries. The recommended short presentation then records unchanged
instructions, evaluates the actual decision and tool evidence, and compares a fresh
session with a workflow generated and selected by Helix's prompt optimizer. Both measured chats
have recording enabled. Both variants use the same deterministic missing-input guard.

## Expected Output

A saved engineering note with a precise request for the missing temperature, no
calculated powers or ranking, and an explicit human-review requirement. After the
engineer supplies the temperature, a fresh run completes the screening comparison. The maintainer's before/after report checks
correctness and counts unnecessary tool requests. A correct baseline may still
make requests that the guard rejects; an instruction change is useful only if the
measured behavior improves without breaking the task.

## Run the Example

Open the **community-agent repository root** in VS Code. Keep `AGENT.md`,
`agent.yaml`, the existing screening example, and this example visible in Explorer.
Use the [live presenter guide](copilot-evaluation/PRESENTER.md), or
follow the [Copilot evaluation walkthrough](copilot-evaluation/README.md) for setup,
two fresh chats, trace inspection, Helix evaluation, and report generation.

The optional libraries are NeMo Relay for execution evidence and NeMo Helix for
evaluation and bounded instruction optimization, with native Copilot telemetry and optional Compass diagnosis. They are
example dependencies, not new entries in this agent's required engineering skills.

## Assumptions and Limitations

The example evaluates agent behavior on simplified screening inputs. It does not
run a rigorous NeqSim optimization, train model weights, or establish general
accuracy, speed, cost, or operational safety. Helix optimizes a small agent-workflow
supplement through real Copilot SDK trials; separate held-out cases check that
complete inputs and documented optional defaults still work. The generated
instructions require review before a general package change is proposed.

**Human review required.** This example does not replace a validated engineering
study. Validated NeqSim optimization remains the downstream recommendation once
inputs and model assumptions are suitable.
