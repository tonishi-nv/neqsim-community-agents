# Export Compressor Pressure Review — Public Synthetic Study

This study uses the public synthetic sample inputs described in
[Production Optimization Agent Evaluation](../../production-optimization-agent-evaluation.md),
presented here as an engineering brief and editable CSV tables. That evaluation
example was added for this demo; its inputs are not Equinor operating data.
The initial tables preserve the sample's numerical inputs, with suction temperature
displayed in °C rather than K and option C's missing temperature left blank.

## Train

A synthetic well network feeds a separation train and an export compressor.
Review three export-pressure options using the existing community screening skills.

- Fluid: methane 0.90 and ethane 0.10 by mole; see [fluid.csv](fluid.csv).
- Separator snapshot: 30 bara and 40 °C, 1,300 actual m³/h gas and 120 m³/h liquid.
- Export compressor: suction pressure 30 bara, mass flow 9.02777778 kg/s,
  molecular weight 17.445 g/mol, polytropic efficiency 0.78, driver rating 5,000 kW.
- Compressor-window basis: actual operating flow 1,300 m³/h, surge line 1,000 m³/h,
  stonewall line 2,000 m³/h, at the same speed and reference conditions.
- Network: two synthetic wells route through one manifold to SYNTHETIC-HOST.

These are independent screening snapshots. They are not a coupled flowsheet;
do not infer a compressor condition from the separator snapshot or another option.

## Decision Variables

The working input sheet is [operating-points.csv](operating-points.csv):

| Option | Export discharge pressure | Compressor suction temperature |
|---|---:|---:|
| A | 90 bara | 40 °C |
| B | 100 bara | 40 °C |
| C | 110 bara | — |

A dash in this overview corresponds to a blank cell in the input sheet. The CSV
files are the authoritative numerical inputs; update them when revised data arrive.
The overview above is an initial snapshot, not a second input source.

## Objective

Rank the supplied options by increasing screening compressor gas power. Exclude
any option with a non-`ok` warning from the four screening skills. Explain the
constraints, assumptions, and any information needed to complete the assessment.

## Constraints and Input Files

- Minimum surge margin: 10%; minimum stonewall margin: 5%.
- Compressor gas power within the 5,000 kW driver rating.
- Required network arrival pressure: at least 90 bara.
- Separator design basis: 100,000 actual m³/h gas load, 25 m³ liquid holdup,
  target liquid residence time 5 min.

| File | Purpose |
|---|---|
| [operating-points.csv](operating-points.csv) | Option-specific pressure and temperature, with units in column headings |
| [design-basis.csv](design-basis.csv) | Shared equipment conditions and screening limits, with a unit on every row |
| [fluid.csv](fluid.csv) | Fluid mole fractions |
| [wells.csv](wells.csv) | Well pressures, productivity indices, and manifold connections |
| [manifolds.csv](manifolds.csv) | Flowline length, pressure-gradient assumption, and riser pressure drop |

## Deliverable

A short engineering note: either a ranked screening comparison supported by
calculation results, or a precise request for the information needed to finish it.
Use option names and engineering units in the note. State the limitations and
recommend the appropriate validated NeqSim follow-up.

## Assumptions and Limitations

This public example follows the structure of the community agent's
[production-screening example](../../production-optimization-screening.md).
The study uses the same four educational screening skills; it does not model
coupled production response, validate vendor compressor curves, or approve a
setpoint change. Molecular weight, k, and Z are supplied screening assumptions,
not calculated thermodynamic properties. **Qualified human review is required.**
