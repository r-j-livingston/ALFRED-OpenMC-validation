# ALFRED OpenMC — Validation

Code-to-code validation of an OpenMC model of the **ALFRED** lead-cooled fast reactor against the published benchmark:

> M. Vitali et al., "A Preliminary Neutronic Analysis of the ALFRED Reactor Core," *PHYSOR 2024*, pp. 2248–2257.

The benchmark itself uses OpenMC, so this is a **code-to-code reproduction**: the goal is to recover the published k-eff, η, and f under the *same* simplifications (2D, single temperature, infinite/reflected lattice) before adding any new physics.

**This model:** OpenMC 0.15.3 · ENDF/B-VIII.0 (primary), JEFF 3.3 (library cross-check) · cold shutdown (293 K) unless noted. Benchmark values are OpenMC 0.13.3-dev.

All Δ values are reported as-is — these are reproductions, not tuned to zero. A consistent **~+200 pcm** offset propagates from the pin cell through every assembled configuration, which is the signature of one inherited systematic rather than per-stage error.

## Validation table

| Config | State | This model (k ± σ) | Published k | Δ (pcm) | Library |
|---|---|---|---|---|---|
| Pin cell | cold | 1.36688 ± 53 pcm | 1.36487 | **+201** | ENDF/B-VIII.0 |
| Pin cell | cold | 1.37328 ± 51 pcm | 1.37143 | +185 | JEFF 3.3 |
| Fuel assembly | cold | 1.30041 ± 21 pcm | 1.29830 | **+211** | ENDF/B-VIII.0 |
| Control super-cell | cold | 1.11843 ± 28 pcm | 1.11679 | **+164** | ENDF/B-VIII.0 |
| Pin cell | hot | 1.35527 ± 49 pcm | 1.35329 | +198 | ENDF/B-VIII.0 |
| Fuel assembly | hot | 1.28648 ± 37 pcm | 1.28422 | +226 | ENDF/B-VIII.0 |
| Control super-cell | hot | 1.10660 ± 31 pcm | 1.10454 | +206 | ENDF/B-VIII.0 |

## Stage notes

### Pin cell (A2) — first k-eff
Single annular MOX pin, cold, reflective infinite lattice. k = 1.36688 ± 53 pcm vs 1.36487 (+201 pcm). Main bug on the way in: a square-vs-hex coolant-area error (lead volume) that read ~2200 pcm low until corrected. The residual +201 pcm is kept, not tuned away.

### Pin cell, deeper (A3) — economy factors + library sensitivity
Reproduced the benchmark's η and f (Vitali Table V) via a material-filtered tally — η = νΣf,fuel / Σa,fuel, f = Σa,fuel / Σa, with "fuel" = the fuel material (O-16 included):

| Quantity | Library | This model | Vitali | Δ |
|---|---|---|---|---|
| η | ENDF/B-VIII.0 | 1.4154 | 1.4155 | −0.007% |
| η | JEFF 3.3 | 1.4223 | 1.4219 | +0.03% |
| f | ENDF/B-VIII.0 | 0.9624 | 0.9616 | +0.08% |
| f | JEFF 3.3 | 0.9628 | 0.9619 | +0.09% |

Library sensitivity reproduced: ENDF → JEFF raises k by **+0.47%** (paper: +0.48%). The ~+200 pcm absolute offset cancels in the library Δ (ENDF +201 / JEFF +185), so the data-library effect is clean. Gotcha: set the cross-section library *before* building materials — ENDF/B-VIII.0 splits carbon into C12/C13 while JEFF carries natural C0.

### Fuel assembly (A4)
Inner fuel assembly: HexLattice of 126 fuel pins + 1 central He dummy, AIM1 wrapper (15.60 → 16.30 mm flat-to-flat), lead gap to the 16.70 mm SA-pitch reflective boundary. k = 1.30041 ± 21 pcm vs 1.29830 (+211 pcm). Pin → assembly reactivity drop (−6647 pcm) matches the paper (−6657) within 10 pcm. Convergence lesson: first run read +346 pcm, of which ~135 was an unconverged fission source; a Shannon-entropy mesh and inactive 40 → 200 settled it.

### Control super-cell (A5)
A central control-rod assembly surrounded by rings of fuel assemblies (1 control + 6 + 12 fuel, reflective). k = 1.11843 ± 28 pcm vs 1.11679 (+164 pcm). The assembly → super-cell drop reproduces the B₄C control worth within ~50 pcm. Control cluster geometry (from Vitali Fig 3b / Table III): **31 B₄C rods** — a four-ring hex (center filled; the six outer-ring corner positions are lead) at 22.4 mm pin pitch — inside a circular bore (r = 7.8 cm), an AIM1 steel block out to the 16.30 hex, and a lead gap to the 16.70 edge. Run: 150 inactive / 300 active / 20,000 particles; entropy flat from batch 1 after bounding the source axially (reflective z-planes) and matching the entropy mesh.

### Hot full power (A6)
All three configurations repeated at operating temperature (fuel 1200 K, absorbers 900 K, structure 700 K) with thermally-expanded geometry and hot densities, selected by a single `state='hot'` switch (`states.py`) that both materials and geometry read from — no forked files. Cross-sections interpolated in temperature (`settings.temperature = {'method': 'interpolation'}`); 1200/900 K are exact ENDF/B-VIII.0 grid points, 700 K interpolates off 600/900.

| Config | Your feedback (cold→hot) | Benchmark | Δ (yours−bench, pcm) |
|---|---|---|---|
| Pin | −1161 pcm | −1158 | −3 |
| Assembly | −1393 pcm | −1408 | +15 |
| Super-cell | −1183 pcm | −1225 | +42 (1σ) |

**Negative temperature coefficient confirmed at every level** — k drops cold→hot throughout (Doppler broadening of ²³⁸U capture + coolant-density reduction). The ~+200 pcm absolute systematic cancels in the feedback, so each ΔT reactivity matches the benchmark within 1σ. Structural thermal expansion uses the single linear factor implied by Table II (1.007319, uniform across all steel dims); the B₄C control pellet is held at cold radius (its expansion coefficient isn't in the benchmark tables, and the effect on a black absorber is negligible) — the one derived-not-exact value, flagged here for honesty.

## Reproducibility
- **OpenMC** 0.15.3; **data**: ENDF/B-VIII.0 (primary), JEFF 3.3 (A3 cross-check). Set `OPENMC_CROSS_SECTIONS` to the chosen library *before* importing the materials module.
- Each configuration's geometry and run settings live in its script (`materials.py`, `pin.py`, `assembly.py`, `super_asm.py`, `postprocess.py`).
- Source is seeded in fuel (`constraints={'fissionable': True}`); k is read only after the Shannon-entropy trace plateaus within the inactive batches.
- Statepoint `.h5` files are not committed — regenerate by running the scripts.

## Status
**Phase A complete** — all six benchmark states (pin / assembly / super-cell, cold and hot) reproduced within a consistent ~+200 pcm systematic, with the cold→hot reactivity feedback matching the benchmark within 1σ at every level. Next: Phase B (predictive extensions past the benchmark — staged temperatures, axial detail, full core).
