"""Run the hybrid route planner and apply the illustrative kinematic time law."""
from __future__ import annotations

import json
import sys
from pathlib import Path

KOD_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = KOD_ROOT.parent
sys.path.insert(0, str(KOD_ROOT))

from iha_hibrit_rota_planlama import hibrit_guvenli_rota_uret
from zaman_parametreleme import KinematikSinirlar, zaman_parametrele


def main() -> int:
    route = hibrit_guvenli_rota_uret(tohum=42)
    if not route.get("kabul", {}).get("kabul_edildi", False):
        raise RuntimeError("The geometric route did not pass the independent safety gate.")

    # These are example limits only. Replace them with limits from the actual UAV.
    limits = KinematikSinirlar(
        maks_hiz_mps=10.0,
        maks_dikey_hiz_mps=3.0,
        maks_ivme_mps2=4.0,
        maks_jerk_mps3=8.0,
        maks_yanal_ivme_mps2=3.0,
    )
    timed = zaman_parametrele(route["P"], limits)

    output = {
        "seed": 42,
        "geometric_safety_gate": route["kabul"],
        "illustrative_limits": {
            name: getattr(limits, name)
            for name in (
                "maks_hiz_mps",
                "maks_dikey_hiz_mps",
                "maks_ivme_mps2",
                "maks_jerk_mps3",
                "maks_yanal_ivme_mps2",
            )
        },
        "duration_s": timed.sure_s,
        "metrics": timed.metrikler,
        "scope": (
            "Sampled translational kinematic postprocessor only; "
            "not a 6-DoF flight-dynamics or operational-safety validation."
        ),
    }
    result_path = KOD_ROOT / "results" / "zaman_parametreleme_ornegi.json"
    result_path.parent.mkdir(parents=True, exist_ok=True)
    result_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(output, ensure_ascii=False, indent=2))
    print(f"Saved: {result_path.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
