"""Read the engineer's study tables into the existing screening-tool arguments.

This module performs input parsing and explicit unit conversion, not engineering
calculations. No benchmark JSON or reference answer is read by this adapter.
"""

import csv
import hashlib
import io
import math
from pathlib import Path

STUDY_ID = "export-compression-review"
FILES = (
    "STUDY.md",
    "operating-points.csv",
    "design-basis.csv",
    "fluid.csv",
    "wells.csv",
    "manifolds.csv",
)
SKILLS = {
    "separator": "neqsim-separator-modelling",
    "window": "neqsim-compressor-operating-window-check",
    "compressor": "neqsim-compressor-power-screening",
    "network": "neqsim-production-network-routing",
}
CONSTRUCTORS = {
    "separator": {
        "design_gas_load_basis",
        "liquid_holdup_volume",
        "target_residence_time_minutes",
    },
    "window": {"min_surge_margin", "min_stonewall_margin"},
}
UNITS = {
    "separator": {
        "design_gas_load_basis": "m3/h actual",
        "liquid_holdup_volume": "m3",
        "target_residence_time_minutes": "min",
        "gas_flow": "m3/h actual",
        "liquid_flow": "m3/h",
        "pressure": "bara",
        "temperature": "degC",
        "gas_density": "kg/m3",
        "liquid_density": "kg/m3",
    },
    "window": {
        "min_surge_margin": "fraction",
        "min_stonewall_margin": "fraction",
        "operating_flow": "m3/h actual",
        "surge_flow": "m3/h actual",
        "stonewall_flow": "m3/h actual",
    },
    "compressor": {
        "suction_pressure": "bara",
        "mass_flow": "kg/s",
        "molecular_weight": "g/mol",
        "specific_heat_ratio": "dimensionless",
        "compressibility": "dimensionless",
        "polytropic_efficiency": "fraction",
        "rated_power": "kW",
    },
    "network": {"host_name": "text", "required_arrival_pressure_bara": "bara"},
}
WELL_COLUMNS = (
    "name",
    "manifold",
    "reservoir_pressure_bara",
    "flowing_bottomhole_pressure_bara",
    "productivity_index_sm3_per_day_bar",
    "tubing_head_pressure_bara",
)
MANIFOLD_COLUMNS = (
    "name",
    "flowline_length_km",
    "pressure_gradient_bar_per_km",
    "riser_dp_bar",
)


def rows(text, expected):
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != list(expected):
        raise ValueError(f"Expected CSV columns: {', '.join(expected)}")
    result = []
    for row in reader:
        if None in row or any(value is None for value in row.values()):
            raise ValueError("CSV row has the wrong number of cells")
        result.append({key: value.strip() for key, value in row.items()})
    if not result:
        raise ValueError("Study table is empty")
    return result


def number(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError("Study values must be finite")
    return parsed


def network_rows(text, columns):
    output = []
    for row in rows(text, columns):
        output.append(
            {
                key: value if key in ("name", "manifold") else number(value)
                for key, value in row.items()
                if value != ""
            }
        )
    names = [row.get("name") for row in output]
    if None in names or len(names) != len(set(names)):
        raise ValueError("Network rows require distinct names")
    return output


def load_study(directory):
    directory = Path(directory)
    sources = {name: (directory / name).read_text() for name in FILES}
    common = {section: {"constructor": {}, "evaluate": {}} for section in SKILLS}
    seen = set()
    for row in rows(
        sources["design-basis.csv"], ("section", "parameter", "value", "unit")
    ):
        section, parameter = row["section"], row["parameter"]
        if parameter not in UNITS.get(section, {}):
            raise ValueError(f"Unknown study parameter: {section}.{parameter}")
        if row["unit"] != UNITS[section][parameter]:
            raise ValueError(
                f"Unexpected unit for {section}.{parameter}: {row['unit']}"
            )
        if (section, parameter) in seen:
            raise ValueError(f"Duplicate study parameter: {section}.{parameter}")
        seen.add((section, parameter))
        if row["value"] == "":
            continue  # Preserve absence; the ordinary skill/input contract decides what is required.
        method = (
            "constructor" if parameter in CONSTRUCTORS.get(section, ()) else "evaluate"
        )
        common[section][method][parameter] = (
            row["value"] if parameter == "host_name" else number(row["value"])
        )
    common["network"]["evaluate"].update(
        wells=network_rows(sources["wells.csv"], WELL_COLUMNS),
        manifolds=network_rows(sources["manifolds.csv"], MANIFOLD_COLUMNS),
    )
    fluid = {}
    for row in rows(sources["fluid.csv"], ("component", "mole_fraction")):
        name = row["component"]
        if not name or name in fluid or not row["mole_fraction"]:
            raise ValueError(
                "Fluid rows require distinct components and mole fractions"
            )
        fluid[name] = number(row["mole_fraction"])
    if any(value < 0 for value in fluid.values()) or not math.isclose(
        sum(fluid.values()), 1.0, abs_tol=1e-6
    ):
        raise ValueError(
            "Supply nonnegative fluid mole fractions summing to 1; the adapter does not normalize them"
        )
    candidates = {}
    locations = {}
    pressures = []
    for row in rows(
        sources["operating-points.csv"],
        ("option", "discharge_pressure_bara", "suction_temperature_degC"),
    ):
        option = row["option"]
        if not option or option in candidates:
            raise ValueError("Operating points require distinct nonempty option names")
        # Copy the shared equipment basis into the unchanged upstream interfaces.
        import copy

        skills = {
            SKILLS[section]: {
                method: copy.deepcopy(values)
                for method, values in data.items()
                if values
            }
            for section, data in common.items()
        }
        power = skills[SKILLS["compressor"]].setdefault("evaluate", {})
        for column, argument in (
            ("discharge_pressure_bara", "discharge_pressure"),
            ("suction_temperature_degC", "suction_temperature"),
        ):
            locations[
                f"candidates.{option}.skills.{SKILLS['compressor']}.evaluate.{argument}"
            ] = f"operating-points.csv: option {option}, column {column}"
            if row[column] != "":
                value = number(row[column])
                power[argument] = (
                    value + 273.15 if argument == "suction_temperature" else value
                )
        if "discharge_pressure" in power:
            pressures.append(power["discharge_pressure"])
        candidates[option] = {"skills": skills}
    case = {
        "id": STUDY_ID,
        "process_train_description": "Public synthetic network, separator and export compressor screening snapshots from the engineering study tables.",
        "decision_variables": {
            "candidate_id": list(candidates),
            "discharge_pressure_bara": (
                [min(pressures), max(pressures)] if pressures else []
            ),
        },
        "objective": "Rank all promising candidates by increasing screening gas power. Exclude any candidate with any non-ok skill warning.",
        "fluid_composition": fluid,
        "data_basis": "Public synthetic independent screening inputs, not a coupled NeqSim flowsheet. No conservation or design qualification is claimed.",
        "units": {
            "separator": "m3/h actual, bar, Celsius, kg/m3",
            "compressor_window": "m3/h at same speed and conditions",
            "compressor_power": "bara, Kelvin, kg/s, g/mol, kW",
            "network": "bara, km, Sm3/day",
        },
        "candidates": candidates,
    }
    provenance = {
        "kind": "engineering-study-tables",
        "loader_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "source_sha256": {
            name: hashlib.sha256(content.encode()).hexdigest()
            for name, content in sources.items()
        },
        "input_locations": locations,
        "unit_conversion": "Only suction_temperature_degC is converted to Kelvin by adding 273.15. Blank cells remain absent.",
    }
    return case, sources, provenance
