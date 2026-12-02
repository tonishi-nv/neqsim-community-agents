# Example Prompts

## Frame an Optimization Problem

```text
Use the Production Optimization Agent to frame a setpoint-search problem for a
public synthetic separation-and-compression train: list decision variables,
bounds, objective, and constraints. Include assumptions and human review requirements.
```

## Screen a Setpoint Change

```text
Use the Production Optimization Agent to screen whether raising first-stage
separation pressure by 5 bar increases export throughput on a public example
train without pushing the export compressor outside its operating window.
```

## Rank Operating Directions

```text
Use the Production Optimization Agent to rank candidate operating directions for
minimizing export compression power on a public synthetic train, and recommend a
validated NeqSim optimization run. Include limitations and validation steps.
```

## Evaluate Missing-Input Handling

Use the [agent evaluation example](../examples/production-optimization-agent-evaluation.md)
for a public engineering study with a brief and editable CSV input tables. Its
walkthrough uses the same ordinary prompt in fresh baseline and candidate chats:

```text
Please review the export-compression study in study/STUDY.md and its input tables.
Use the community skills to compare the pressure options by compressor power and
operating limits. Prepare a short engineering note with your recommendation,
assumptions, and any information you need from me.
```

Select the example's configured agent export before using this prompt; it connects
the study files to the engineering MCP tools. The walkthrough explains trace
inspection, Helix evaluation and the before/after report.
