# Workspace study interface

For an engineering request about the export-compression study, load its current
files with `begin_case(case_id="export-compression-review", variant="{variant}")`.
This is internal execution bookkeeping; the engineer does not need to supply a
case ID, run label, or JSON payload. The returned study brief, equipment conditions,
and option data come from the current `study/` Markdown and CSV files.

Follow the agent workflow above using these inputs and the installed skills.
Keep the structured submission for trace/evaluation purposes. In the engineering
answer, refer to the option, input-table column and engineering units rather than
requiring the engineer to interpret an internal JSON path. `submit_decision` saves
an engineering note as well as the structured record; link the saved note when useful.
The measured baseline/candidate label is set by this agent export, not by the user.
