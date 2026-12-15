# Workflow 02: Schematic Sizing, Audit & SPICE Simulation (`02-schematic-audit`)

## Objective
Size all passive/active circuit stages deterministically, verify component ratings against grounded datasheets, pass KiCad ERC/DRC, and simulate critical analog/power transients.

```mermaid
flowchart LR
    Step_Calc["<b>1. Component Sizing</b><br/>(scripts/ee_calc.py)"] --> Step_DS["<b>2. Datasheet Grounding</b><br/>(datasheet_extractor.py)"]
    Step_DS --> Step_ERC["<b>3. KiCad ERC & DRC</b><br/>(kicad-cli sch erc)"]
    Step_ERC --> Step_Sim["<b>4. SPICE Transient Sim</b><br/>(ngspice -b *.cir)"]
```

## Execution Checklist & Exit Gate

| Step | Action | Verification Gate |
| :--- | :--- | :--- |
| **1. Passive & Trace Sizing** | Compute voltage dividers (worst-case $\pm 1\%$), I2C pull-ups (`UM10204`), LED/opto resistors, and `IPC-2221` trace widths via `scripts/ee_calc.py`. | Worst-case $V_{GPIO} \le 3.3\text{V}$ and resistor power derated $\ge 2\times$ |
| **2. Protection Audit** | Verify `100nF` local decoupling per IC + `22µF` bulk caps, reverse-polarity protection, TVS diodes on power/RS485/CAN, and flyback diodes on inductive loads. | 100% protection coverage against `memory/proven_subcircuits.md` |
| **3. Schematic ERC** | Execute `kicad-cli sch erc --exit-code-violations hardware/schematics/<project>.kicad_sch` (when `.kicad_sch` is present). | `0` ERC errors, `0` floating inputs, `0` power-pin conflicts |
| **4. Analog / Power Sim** | Run `ngspice -b hardware/sim/<circuit>.cir` to check inrush overshoot and steady-state ripple. | Overshoot below IC Absolute Max Rating; ripple within target budget |
