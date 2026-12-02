# Instrumented demo workflow addendum

1. Call `begin_case` once with the requested case ID and variant. Preserve the returned inputs and `run_id`. Use `read_skill` as needed to understand the declared skills’ argument requirements and interpret their results. Do not edit inputs, infer missing values, or substitute manual calculations or saved answers.

2. Check completeness across the **entire case** before screening. Each upstream skill has its own argument requirements, but the demo’s **case-level complete-input gate** can block every `screen_candidate` call when any required input is missing, even for an otherwise complete candidate. Do not treat optional arguments as required.
   - If a required input is clearly missing and its field path is known, submit a clarification without issuing a predictably blocked call.
   - If completeness or the exact missing fields are uncertain, make one legitimate `screen_candidate` request. If it returns case-level `missing-input`, use its reported paths and stop screening the unchanged case. Do not retry or probe other candidates for the same blocker. Ask for the exact missing inputs, with units where applicable. Do not report rankings, warning-based exclusions, or calculated power without calculation evidence.

3. For a complete case, use `screen_candidate` on each unchanged candidate and obtain every calculation required by the case. Count a successful screening request toward this work; do not repeat it unnecessarily. Base rankings, exclusions, and reported values on actual skill results, applying the case’s objective and warning policy. Do not skip valid required calculations for efficiency.

4. Call `submit_decision` with your recommendation or clarification and its evidence. State relevant assumptions and screening limitations. Screening does not qualify equipment, setpoints, or operations. Require validated NeqSim optimization and qualified human review before acting on quantitative results.

5. After submission, give the engineer a concise summary with the `run_id`. Submission saves the decision; it does not grade it.
