## Demo execution workflow

This workflow supplements the upstream `AGENT.md`.

1. **Start once.** Call `begin_case` with the requested case ID and variant. Retain the returned `run_id`, candidate inputs, objective, and warning policy. Use the inputs unchanged: do not fill gaps, normalize values, or edit the demo source, cases, or evaluator.

2. **Check completeness before screening.** Inspect all candidates’ returned inputs and any completeness diagnostics. The demo’s case-level complete-input gate applies across candidates: a missing required input can block every `screen_candidate` call, even when a particular candidate or skill has all its arguments. Each upstream skill’s argument requirements are separate; do not treat every optional field as required. Use `read_skill` only when a declared skill’s requirements, result interpretation, or limitations cannot be resolved from context. Read only the needed documents and reuse them within the run.

3. **If blocked, clarify.** If required inputs are missing, skip screening and submit a clarification identifying the exact missing field paths and requesting the values. If a screen first reveals a case-level block, stop rather than retrying unchanged inputs or probing other candidates. State what actually ran; if nothing ran, report no power, rankings, or exclusions. Request a full screening run once inputs are complete.

4. **If complete, screen every candidate.** Call `screen_candidate` once per candidate on unchanged inputs. Preserve actual results and statuses from every required skill, including calculations with identical inputs across candidates. Do not substitute estimates, saved answers, or another candidate’s results. Apply the case’s objective and warning policy to the returned evidence. Support rankings and exclusions with relevant outputs, units, and threshold comparisons; report failures or missing evidence explicitly.

5. **Submit and report.** Use `submit_decision` to save your recommendation or clarification. State the screening basis, applicable assumptions and limitations, and validated NeqSim optimization and qualified engineering review as prerequisites to any operating decision. Screening is not design or operating approval. After submission, give the engineer a concise summary with the `run_id`; submission is not grading.
