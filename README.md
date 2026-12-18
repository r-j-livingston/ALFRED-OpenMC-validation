# ALFRED OpenMC — Validation

An OpenMC model of the **ALFRED** lead-cooled fast reactor (newcleo/ENEA), built from published materials and dimensions and validated against the Vitali *PHYSOR 2024* benchmark. k-eff is reproduced across all six cold and hot configurations within **164–226 pcm**, and the cold→hot reactivity feedback matches the benchmark within ~1σ.

Full per-stage notes, method, and reproducibility detail: **[VALIDATION.md](VALIDATION.md)**.

## Results (ENDF/B-VIII.0)

| Config | State | This model (k ± σ) | Vitali 2024 | Δ (pcm) |
|---|---|---|---|---|
| Pin cell | cold | 1.36688 ± 53 pcm | 1.36487 | +201 |
| Pin cell | hot | 1.35527 ± 49 pcm | 1.35329 | +198 |
| Fuel assembly | cold | 1.30041 ± 21 pcm | 1.29830 | +211 |
| Fuel assembly | hot | 1.28648 ± 37 pcm | 1.28422 | +226 |
| Control super-cell | cold | 1.11843 ± 28 pcm | 1.11679 | +164 |
| Control super-cell | hot | 1.10660 ± 31 pcm | 1.10454 | +206 |

A single ~+200 pcm systematic, born at the pin cell and carried cleanly through assembly and temperature — one explainable residual, not six independent errors. It cancels in the cold→hot feedback, so the negative temperature coefficient matches the benchmark within ~1σ at every level (yours−bench: −3 / +15 / +42 pcm).

## Reproduce 

```bash
# requires OpenMC 0.15.3 and ENDF/B-VIII.0 cross-sections
python pin.py         # pin cell
python assembly.py    # fuel assembly
python super_asm.py   # control super-cell
```

Cold vs hot is a single switch: set `state = 'cold' | 'hot'` at the top of each run script (all state-dependent values live in `states.py`). JEFF 3.3 is used only for the A3 library cross-check.

## Layout

- `materials.py` — the five ALFRED materials (MOX, lead, AIM1 steel, B₄C, He)
- `pin.py` / `assembly.py` / `super_asm.py` — pin cell, fuel assembly, control super-cell
- `states.py` — cold/hot temperatures, densities, and thermally-expanded dimensions
- `postprocess.py` — η / f economy factors
- `VALIDATION.md` — full validation table, per-stage notes, and method

## Reference

M. Vitali, A. Falabino, D. Tomatis, V. Carta, *A Preliminary Neutronic Analysis of the ALFRED Reactor Core*, PHYSOR 2024, pp. 2248–2257.
