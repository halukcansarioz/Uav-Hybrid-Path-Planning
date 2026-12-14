# Hybrid 3D UAV Path Planning with Metaheuristic AI (PSO / GA) and Analytical Gradient Optimization (L-BFGS-B)

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

Kocaeli University, Graduate School of Natural and Applied Sciences, Computer Engineering — **BLM 599 Optimization Theory** Term Project  
**Author:** Haluk Can Sarıöz (`255112046`) · **Version / Date:** December 13, 2026  
📓 [Open in Google Colab](Colab/IHA_Hibrit_Rota_Planlama_Colab.ipynb)

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Installation & Usage](#installation--usage)
- [Experiments & Results](#experiments--results)
- [Project Structure](#project-structure)
- [Limitations](#limitations)
- [License](#license)
- [Contact](#contact)

---

## Overview

This repository presents a hybrid 3D Unmanned Aerial Vehicle (UAV) path planning framework that combines global metaheuristic search (**Particle Swarm Optimization — PSO** and **Genetic Algorithm — GA**) with analytical gradient-based B-spline trajectory optimization (**SciPy L-BFGS-B**, alongside **Adam**, **Nesterov**, and **Armijo Gradient Descent**). The pipeline bridges global obstacle-avoidance exploration with smooth, low-curvature local refinement and enforces a strict safety acceptance gate.

---

## Features

- **Hybrid Optimization Pipeline:** Global waypoint initialization via PSO/GA followed by analytical gradient smoothing on B-spline trajectories.
- **Mandatory Safety Acceptance Gate (`guvenlik_kabul_kontrolu`):** Post-optimization validation across 10,000 sample points plus adaptive sub-sampling on critical segments to verify `min_clearance >= 3.0 m`.
- **Comprehensive Benchmarking:** Side-by-side evaluation of 8 solvers across path length, minimum clearance, maximum turn angle, maximum curvature, and parametric jerk².
- **Türkiye GIS Corridor Simulator:** Interactive map-based corridor validation integrating Open-Meteo Copernicus DEM (`8×8` grid) and LTAA/LTBB FIR airspace layers.
- **Automated Testing & CI:** 14 unit tests covering finite-difference gradient verification, B-spline derivative consistency, JSON/CSV schema validation, and GIS scenario invariants via GitHub Actions (`.github/workflows/tests.yml`).

---

## Installation & Usage

- **Python Requirement:** `Python >= 3.10` (Verified environment: `Python 3.11`, Linux `x86_64` CPU)

```bash
git clone https://github.com/halukcansarioz/Uav-Hybrid-Path-Planning
cd Uav-Hybrid-Path-Planning
pip install -r Kod/requirements.txt
```

### Quick Method Comparison
```bash
python Kod/iha_hibrit_rota_planlama.py
```

### Generate All Experiments, JSON/CSV Outputs, and Plots
```bash
python Kod/experiments/run_all.py
```

### Run Unit Tests (`14/14 OK — Local Verification`)
```bash
python -m unittest discover -s Kod/tests -p "test_*.py" -v
```
> **Latest local test run:** `Ran 14 tests in 32.400s — OK` (`14/14` passed; including analytical gradient finite-difference verification, 10,000-point + adaptive segment-based mandatory `guvenlik_kabul_kontrolu`, safety classification across all 8 solvers, `B-spline` $d_1/d_2$ finite-difference derivative consistency, validation of all JSON/CSV outputs, and GIS 8-scenario invariance checks). The GitHub Actions CI workflow is defined in `.github/workflows/tests.yml` and runs automatically on every `push` and `pull_request`.

---

## Experiments & Results

Benchmark scenario: **`100 × 100 × 50 m`**, 8 obstacles, `d_safe = 3.0 m`, `w_obs = 28.0`.

![3D Trajectory Comparison](Kod/results/figures/fig1_3d_trajectories.png)

| Method | Path (m) | Min. Clearance (10k) | 3 m Rule | Max. Turn (°) | Max. Curvature | Parametric Jerk² |
|---|---:|---:|:---:|---:|---:|---:|
| Gradient Only (SciPy L-BFGS-B) | 151.07 | −0.6970 m | Failed | 6.08 | 0.2028 | 9.67 × 10⁷ |
| PSO Only (Piecewise Linear) | 150.91 | 3.0160 m | Passed | 41.25 (WP) | 0.2928 (Proxy) | 9.68 × 10⁹ |
| GA Only (Piecewise Linear) | 150.14 | 3.0878 m | Passed | 22.15 (WP) | 0.1692 (Proxy) | 4.27 × 10⁹ |
| Hybrid (PSO + Armijo GD) | 149.05 | 2.2057 m | Failed | 1.17 | 0.0241 | 3.11 × 10⁶ |
| Hybrid (PSO + Nesterov) | 149.17 | 2.4463 m | Failed | 1.27 | 0.0260 | 1.69 × 10⁶ |
| Hybrid (PSO + Adam) | 150.36 | 3.0299 m | Passed | 1.50 | 0.0320 | 3.75 × 10⁶ |
| **Hybrid (PSO + SciPy L-BFGS-B)** | **150.93** | **3.3188 m** | **Passed** | **1.18** | **0.0234** | **5.24 × 10⁵** |
| Hybrid (GA + SciPy L-BFGS-B) | 150.33 | 2.9933 m | Failed | 1.24 | 0.0255 | 5.54 × 10⁵ |

* **Key Hybrid Improvement (`PSO → PSO + L-BFGS-B`, Geometric Smoothness):** The hybrid stage does not shorten the path (`150.91 m → 150.93 m`, `+0.02 m`); the primary gain is **geometric smoothness improvement at comparable path length** — a **97.14%** reduction in maximum turn angle (`41.25° → 1.18°`), **92.01%** in curvature (`0.2928 → 0.0234`), **75.13%** in parametric 2nd-derivative RMS (`1089.98 → 271.05`), and **99.995%** in parametric jerk² (`9.68×10⁹ → 524,231.6`).
* **Mandatory Safety Acceptance Gate (`guvenlik_kabul_kontrolu`):** After optimization, 10,000 sample points and adaptive sub-sampling on critical segments are evaluated; only paths satisfying `min_aciklik >= 3.0 m` (`PSO + L-BFGS-B` `3.3188 m`, `PSO + Adam` `3.0299 m`) are accepted, while hybrids falling below the threshold (`Armijo GD`, `Nesterov`, `GA + L-BFGS-B`) are marked as failed.
* **Algorithm Note:** The main hybrid pipeline (`yontem="lbfgs"`) uses the standard **SciPy `L-BFGS-B`** solver. The codebase also includes `lbfgs_b_sifirdan()` (a custom box-projected L-BFGS-like solver) for educational and benchmarking comparisons.

---

## Project Structure

- **Report:** [`Rapor/IHA_Hibrit_Rota_Planlama_Raporu.pdf`](Rapor/IHA_Hibrit_Rota_Planlama_Raporu.pdf) · [`DOCX`](Rapor/IHA_Hibrit_Rota_Planlama_Raporu.docx)
- **Presentation:** [`Sunum/Sunum_Haluk_Can_Sarioz.pptx`](Sunum/Sunum_Haluk_Can_Sarioz.pptx)
- **Google Colab:** [`Colab/IHA_Hibrit_Rota_Planlama_Colab.ipynb`](Colab/IHA_Hibrit_Rota_Planlama_Colab.ipynb)
- **Türkiye GIS Simulator:** [`CBS/iha_turkiye_harita_rota_planlama.html`](CBS/iha_turkiye_harita_rota_planlama.html) · [GIS Validation Results](CBS/cbs_corridor_results.json)
- **References:** [`Kaynaklar/00_KAYNAK_DIZINI.txt`](Kaynaklar/00_KAYNAK_DIZINI.txt)

---

## Limitations

- The B-spline derivatives (`acc_rms_param`, `jerk_kare_ort_param`) are parametric smoothness indicators computed over the normalized curve parameter $u \in [0, 1]$ rather than physical time $t$ (they are not physical $\text{m/s}^2$ or $\text{m/s}^3$ values).
- The current simulation does not include hard kinodynamic velocity/acceleration/thrust constraints, physical time parameterization $s(t)$, or a battery/energy consumption model.
- Real-world hardware/flight testing has not yet been conducted; the Jetson Orin Nano + ROS 2 + Pixhawk/PX4 integration is presented solely as a proposed system architecture.
- The Türkiye GIS corridor validations (5 Türkiye corridors + `short_25km`, `long_2500km`, `dateline_180`; `d_safe = 6 km`, Open-Meteo Copernicus DEM `8×8` grid, and LTAA/LTBB FIR airspace layers) form a separate GIS validation suite from the `100 × 100 × 50 m` simulation and do not constitute real flight tests. After positioning endpoints outside NFZ/TMA buffers, all 7 obstacle-containing scenarios satisfy the 6 km requirement (`Kocaeli–Ankara` `6.10 km`, `Istanbul–Bursa` `7.38 km`, `Ankara–Konya` `6.32 km`, `Izmir–Antalya` `7.74 km`, `Erzurum–Trabzon` `6.36 km`, `short_25km` `15.88 km`, `long_2500km` `7.65 km`; obstacle-free `dateline_180` is `null`).

---

## License

This project is licensed under the [MIT License](LICENSE).

---

## Contact

**Haluk Can Sarıöz** — [GitHub](https://github.com/halukcansarioz)
