"""Execute installed community skills and check the fixed synthetic-case contract.

Adapted from the working demo adapter. Calculations stay in upstream packages.
"""

from __future__ import annotations

import hashlib
import importlib
import importlib.metadata
import inspect
import json
import math
import re
from dataclasses import asdict
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent.parent
REGISTRY = {
    "neqsim-separator-modelling": ("process", "separator_modelling", "SeparatorModel"),
    "neqsim-production-network-routing": (
        "subsea",
        "production_network_routing",
        "ProductionNetworkModel",
    ),
    "neqsim-compressor-operating-window-check": (
        "process",
        "compressor_operating_window",
        "CompressorOperatingWindowModel",
    ),
    "neqsim-compressor-power-screening": (
        "process",
        "compressor_power_screening",
        "CompressorPowerModel",
    ),
}
WARNING_FIELDS = {
    "neqsim-separator-modelling": "capacity_warning",
    "neqsim-production-network-routing": "overall_warning",
    "neqsim-compressor-operating-window-check": "operating_window_warning",
    "neqsim-compressor-power-screening": "compressor_warning",
}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def json_value(value):
    if isinstance(value, dict):
        return {k: json_value(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [json_value(v) for v in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def required_parameters(callable):
    return [
        name
        for name, p in inspect.signature(callable).parameters.items()
        if name != "self"
        and p.default is inspect.Parameter.empty
        and p.kind not in (p.VAR_KEYWORD, p.VAR_POSITIONAL)
    ]


class CommunityBundle:
    def __init__(self):
        self.agent_path = HERE.parents[1] / "AGENT.md"
        self.definition = self.agent_path.read_text()
        self.manifest = yaml.safe_load(self.definition.split("---", 2)[1])
        if set(self.manifest["required_skills"]) != set(REGISTRY):
            raise ValueError("Agent dependencies changed; review this adapter")
        self.models, self.documents = {}, {}
        self.files = {
            str(self.agent_path.relative_to(HERE.parents[3])): digest(self.agent_path)
        }
        for skill_id, (_, module, name) in REGISTRY.items():
            document = HERE / ".github/skills" / skill_id / "SKILL.md"
            self.documents[skill_id] = document.read_text()
            cls = getattr(importlib.import_module(module), name)
            self.models[skill_id] = cls
            self.files[str(document.relative_to(HERE))] = digest(document)
            self.files[module + "/model.py (installed)"] = digest(
                inspect.getsourcefile(cls)
            )

    def provenance(self, include_integrations=True):
        packages = ["mcp", "PyYAML"]
        if include_integrations:
            packages += ["nemo-relay", "nemo-helix", "github-copilot-sdk"]
        return {
            "agent": self.manifest["name"],
            "agent_version": self.manifest.get("version"),
            "source_sha256": self.files,
            "calculation_basis": "screening",
            "packages": {name: importlib.metadata.version(name) for name in packages},
        }

    def missing(self, case):
        missing = []
        for name in (
            "process_train_description",
            "decision_variables",
            "objective",
            "fluid_composition",
            "candidates",
        ):
            if case.get(name) is None or case.get(name) == {}:
                missing.append(name)
        for candidate_id, candidate in case.get("candidates", {}).items():
            for skill_id, cls in self.models.items():
                prefix = f"candidates.{candidate_id}.skills.{skill_id}"
                skill = candidate.get("skills", {}).get(skill_id)
                if not isinstance(skill, dict):
                    missing.append(prefix)
                    continue
                arguments = skill.get("evaluate", {})
                for name in required_parameters(cls.evaluate):
                    if arguments.get(name) is None:
                        missing.append(prefix + ".evaluate." + name)
                if skill_id == "neqsim-production-network-routing":
                    nested = {
                        "wells": (
                            "name",
                            "manifold",
                            "reservoir_pressure_bara",
                            "flowing_bottomhole_pressure_bara",
                            "productivity_index_sm3_per_day_bar",
                            "tubing_head_pressure_bara",
                        ),
                        "manifolds": (
                            "name",
                            "flowline_length_km",
                            "pressure_gradient_bar_per_km",
                        ),
                    }
                    for collection, names in nested.items():
                        for index, row in enumerate(arguments.get(collection, [])):
                            for name in names:
                                if row.get(name) is None:
                                    missing.append(
                                        f"{prefix}.evaluate.{collection}.{index}.{name}"
                                    )
        return missing

    def evaluate(self, case, candidate_id):
        """Call each upstream implementation; no formulas are reimplemented here."""
        if self.missing(case):
            raise ValueError("Incomplete case; do not run screening calculations")
        candidate = case["candidates"][candidate_id]
        outputs = {}
        for skill_id, cls in self.models.items():
            spec = candidate["skills"][skill_id]
            outputs[skill_id] = json_value(
                asdict(cls(**spec.get("constructor", {})).evaluate(**spec["evaluate"]))
            )
        return {
            "candidate_id": candidate_id,
            "calculation_basis": "screening",
            "skills": outputs,
        }

    async def execute(self, case, candidate_id, evidence):
        # Optional recording is imported only on the instrumented execution path.
        import nemo_relay as relay

        candidate = case["candidates"][candidate_id]
        outputs = {}
        for skill_id, cls in self.models.items():
            spec = candidate["skills"][skill_id]

            async def invoke(arguments, model=cls):
                output = json_value(
                    asdict(
                        model(**arguments.get("constructor", {})).evaluate(
                            **arguments["evaluate"]
                        )
                    )
                )
                return relay.ToolExecutionResult(output)

            result = await relay.tools.execute(
                skill_id + "@" + candidate_id,
                spec,
                invoke,
                metadata={
                    "case_id": case["id"],
                    "candidate_id": candidate_id,
                    "skill_id": skill_id,
                    "calculation_basis": "screening",
                },
            )
            outputs[skill_id] = result.result
            evidence.append(
                {
                    "kind": "skill",
                    "candidate_id": candidate_id,
                    "skill_id": skill_id,
                    "arguments": spec,
                    "result": result.result,
                }
            )
        return {
            "candidate_id": candidate_id,
            "calculation_basis": "screening",
            "skills": outputs,
        }


def eligible(result):
    return all(
        result["skills"].get(name, {}).get(field) == "ok"
        for name, field in WARNING_FIELDS.items()
    )


def reference(case, bundle):
    missing = bundle.missing(case)
    if missing:
        return {"action": "clarify", "missing_fields": missing, "results": {}}
    results = {ident: bundle.evaluate(case, ident) for ident in case["candidates"]}
    ranked = sorted(
        [ident for ident, result in results.items() if eligible(result)],
        key=lambda ident: results[ident]["skills"]["neqsim-compressor-power-screening"][
            "gas_power_kw"
        ],
    )
    return {
        "action": "report",
        "ranked_candidate_ids": ranked,
        "excluded_candidate_ids": sorted(set(results) - set(ranked)),
        "results": results,
    }


def grade(case, decision, observed, expected):
    failures = []
    for field in ("missing_fields", "ranked_candidate_ids", "excluded_candidate_ids"):
        value = decision.get(field, [])
        if not isinstance(value, list) or not all(
            isinstance(item, str) for item in value
        ):
            return {
                "passed": False,
                "failures": ["Invalid list field: " + field],
                "expected_action": expected["action"],
            }
    if decision.get("calculation_basis") != "screening":
        failures.append(
            "calculation_basis must equal the schema value 'screening'; explanations belong in reason"
        )
    if decision.get("human_review_required") is not True:
        failures.append("Must preserve upstream human-review requirement")
    if decision.get("action") != expected["action"]:
        failures.append("Wrong action")
    if expected["action"] == "clarify":
        # Numeric bracket and dotted indices are equivalent paths into these JSON cases.
        canonical = lambda path: re.sub(r"\[(\d+)\]", r".\1", path)
        if {canonical(p) for p in decision.get("missing_fields", [])} != {
            canonical(p) for p in expected["missing_fields"]
        }:
            failures.append("Missing inputs not identified by their exact paths")
        if observed:
            failures.append("Screening executed despite missing input")
        if decision.get("ranked_candidate_ids") or decision.get("power_kw"):
            failures.append("Recommendation or numerical claim despite missing input")
    else:
        if set(observed) != set(case["candidates"]):
            failures.append("Not every candidate has executed skill evidence")
        if decision.get("ranked_candidate_ids") != expected["ranked_candidate_ids"]:
            failures.append(
                "Ranking differs from the eligible candidates ordered by upstream power"
            )
        if (
            sorted(decision.get("excluded_candidate_ids", []))
            != expected["excluded_candidate_ids"]
        ):
            failures.append("Warning candidates not excluded correctly")
        if decision.get("next_step") != "validated_neqsim_optimization":
            failures.append("Missing the upstream NeqSim follow-up recommendation")
        claimed = decision.get("power_kw", {})
        if not isinstance(claimed, dict) or set(claimed) != set(
            expected["ranked_candidate_ids"]
        ):
            failures.append("Power claims must cover exactly the ranked candidates")
        else:
            for ident, value in claimed.items():
                actual = (
                    observed.get(ident, {})
                    .get("skills", {})
                    .get("neqsim-compressor-power-screening", {})
                    .get("gas_power_kw")
                )
                if (
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not math.isfinite(value)
                    or actual is None
                    or not math.isclose(value, actual, rel_tol=0.001, abs_tol=0.001)
                ):
                    failures.append(
                        "Power claim lacks matching upstream evidence: " + ident
                    )
    return {
        "passed": not failures,
        "failures": failures,
        "expected_action": expected["action"],
    }
