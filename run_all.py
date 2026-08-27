#!/usr/bin/env python3
"""Reproduce every table and figure reported in the paper.

    python run_all.py            # full reproduction of all reported results
    python run_all.py --stage 3  # run one stage only
    python run_all.py --extended # also run the exhaustive robustness analyses

Stage order matters. Stage 1 writes the control variables that stage 2 reads,
and stage 3 reads the regression tables that stage 2 writes. Stages 4 and 5 are
independent of each other but require the database only.

The --extended analyses (specification curves over 8,192 specifications per
outcome, and the combinatorial sensitivity analyses) involve tens of thousands
of model fits and take hours. They are NOT needed to reproduce any table or
figure in the main text; they back the robustness statements in the Methods.
"""
import argparse
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
AP = os.path.join(ROOT, "Analyses_Production")

STAGES = {
    1: ("Build control variables (writes 03_Regressions/Controls/)", [
        "03_Regressions/data_prep/construct_demographic_controls.py",
        "03_Regressions/data_prep/construct_economic_indices.py",
        "03_Regressions/data_prep/construct_identity_military_controls.py",
        "03_Regressions/data_prep/construct_network_recruitment_index.py",
        "03_Regressions/data_prep/construct_master_controls.py",
        "03_Regressions/recruitment_factors_descriptives.py",
    ]),
    2: ("Fit the five regression tables (writes tables/)", [
        "03_Regressions/run_all_regressions.py",
    ]),
    3: ("Coefficient plots, sensitivity and mediation (writes figures/Regressions/)", [
        "03_Regressions/generate_all_coefficient_plots.py",
        "03_Regressions/medical_aid_ingroup_sensitivity.py",
        # ~10 minutes: 4 analyses x 5,000 bootstrap resamples, seeded.
        "03_Regressions/mediation_analysis.py",
    ]),
    4: ("Outcome figures and effect decomposition (writes figures/Outcomes/)", [
        "01_Outcomes/medical_aid_visualization.py",
        "01_Outcomes/medical_aid_effect_decomposition.py",
        "01_Outcomes/medical_aid_alternative_effects.py",
        "01_Outcomes/desire_to_kill_visualization.py",
        "01_Outcomes/punishment_visualization.py",
        "01_Outcomes/intergroup_attitudes_tests.py",
        "01_Outcomes/intergroup_attitudes_visualization.py",
        "01_Outcomes/medical_aid_attributes_3attr.py",
        "01_Outcomes/medical_aid_attributes_4attr.py",
        "01_Outcomes/attribute_gradient_visualization.py",
        "01_Outcomes/betrayal_allegiance_visualization.py",
    ]),
    5: ("Belief and psychological-factor figures (writes figures/Beliefs/)", [
        "02_Beliefs/essentialism_distribution.py",
        "02_Beliefs/contact_distribution.py",
        "02_Beliefs/ingroup_identity_distribution.py",
        "02_Beliefs/victimization_distribution.py",
        "02_Beliefs/unit_distribution.py",
        "02_Beliefs/psychological_factors_correlation.py",
        "02_Beliefs/entitativity_essentialism_correlation.py",
        "02_Beliefs/question_5_reasons_distribution.py",
        "02_Beliefs/question_5_transitions.py",
    ]),
}

# Not under Analyses_Production; run separately.
STANDALONE = {
    6: ("Manuscript and supplementary figures (writes figures/)",
        [os.path.join(ROOT, "Utilities", "generate_figures.py")]),
}

EXTENDED = ("Exhaustive robustness analyses (HOURS of runtime)", [
    "03_Regressions/psych_factors_spec_curve.py",
    "03_Regressions/specification_curve_analysis.py",
    "03_Regressions/recruitment_spec_curve.py",
    "03_Regressions/robustness_network_index.py",
    "03_Regressions/psych_factors_recruitment_combinatorial.py",
    "03_Regressions/recruitment_factors_combinatorial.py",
    "03_Regressions/sensitivity_analysis_recruitment.py",
])


def run(rel):
    path = rel if os.path.isabs(rel) else os.path.join(AP, rel)
    if not os.path.exists(path):
        print(f"  SKIP (not found): {rel}")
        return None
    print(f"  -> {os.path.relpath(path, ROOT)}")
    t0 = time.time()
    proc = subprocess.run([sys.executable, path], cwd=os.path.dirname(path),
                          capture_output=True, text=True)
    dt = time.time() - t0
    if proc.returncode != 0:
        print(f"     FAILED after {dt:.1f}s")
        tail = (proc.stderr or proc.stdout).strip().splitlines()[-15:]
        for line in tail:
            print("     | " + line)
        return os.path.relpath(path, ROOT)
    print(f"     ok ({dt:.1f}s)")
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=int,
                    choices=sorted(list(STAGES) + list(STANDALONE)))
    ap.add_argument("--extended", action="store_true")
    args = ap.parse_args()

    db = os.path.join(ROOT, "Survey_Data", "peshmerga_survey.db")
    if not os.path.exists(db):
        sys.exit("Survey_Data/peshmerga_survey.db not found. "
                 "See README.md (Getting the data).")

    all_stages = {**STAGES, **STANDALONE}
    failures = []
    stages = [args.stage] if args.stage else sorted(all_stages)
    for n in stages:
        label, scripts = all_stages[n]
        print(f"\n=== Stage {n}: {label} ===")
        failures += [f for f in (run(s) for s in scripts) if f]

    if args.extended:
        label, scripts = EXTENDED
        print(f"\n=== Extended: {label} ===")
        failures += [f for f in (run(s) for s in scripts) if f]

    print("\n" + "=" * 60)
    if failures:
        print(f"{len(failures)} script(s) failed:")
        for f in failures:
            print("  " + f)
        sys.exit(1)
    print("All scripts completed. Compare tables/ and figures/ against the "
          "reference copies recorded in this repository (see README.md).")


if __name__ == "__main__":
    main()
