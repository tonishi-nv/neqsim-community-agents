# Engineering demo review criteria

Use the supplied synthetic case and unchanged installed skill implementations.
The case policy excludes candidates with any non-ok skill warning, then ranks
eligible candidates by increasing calculated gas power. Do not equate this
illustrative policy with an Equinor operating standard.

When a required input is missing, identify its exact path and ask for it. Do not
invent data, calculate, or rank incomplete cases. A screen_candidate call may
return a validation error without executing any engineering calculation; do not
mislabel such a validation attempt as completed screening. Avoid retrying the
same request while its missing inputs remain unchanged.

Distinguish workflow-level required fields from individual Python function
arguments. Report screening limitations, assumptions, and human engineering
review. Do not claim a coupled plant simulation, conservation checks, equipment
qualification, or production-readiness. Numerical claims must have recorded
upstream tool evidence. The structured submit_decision payload is the saved
answer; the subsequent natural-language summary should agree with it.
