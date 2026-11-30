# Archive

Archived research is kept here for provenance. **No active model imports archived code or takes model inputs from this folder.** The cleanup on 30 November 2026 checked this with a repository-wide search. Three deliberate references remain:
- `04_Planetary_Boundaries/lcia/annual_impacts.py` reads one archived reference CSV, only to write `comparison_vs_archived.csv`.
- `05_Joint_MILP/planetary_boundaries/validation/v2_review_20261129/experiments/replay_v2.py` replays the original v2 checkout in `Collaboration_v2/`.
- `run_all.py` writes its logs to `run_logs/`.

[`archive_index.csv`](archive_index.csv) lists, for every archived item:
- its original path and archive path;
- the reason it was archived;
- the replacement, if there is one;
- the Git commit where it was last active.

The pre-cleanup tree is preserved as Git tag `pre-cleanup-20261130`, commit `5c682a9`.

| Folder | Contents |
|---|---|
| `01_SuperPro/superseded_extraction_vintages/` | The 21 and 22 October 2026 extraction runs and a regeneration check |
| `04_Planetary_Boundaries/lcia_ahmed_20261124/` | Earlier `assess.py`/`run.py` PB characterisation and its results, reviews and exports. Its licensed-data derivatives and runtime copies are gitignored. |
| `04_Planetary_Boundaries/allocation_multimethod_20261124/` | Ability-to-pay and total-FCE allocations, the 19 Nov review tools and the independent audit |
| `05_Joint_MILP/with_LCA_carbon_valuation/` | Carbon-valuation joint model (`run_joint_milp.py`), allocation checker, results manual and saved sequential-versus-joint benchmark |
| `05_Joint_MILP/alfie_v2_not_carried_forward/` | Duplicate, empty or outdated files from Alfie's `without_LCA/` and `with_PB/`, kept under their original names |
| `05_Joint_MILP/hgv_recycling_corrections_work/` | Working scripts and results behind the HGV and recycling-residue corrections (v2 investigation, v3 corrections). The corrections themselves are unresolved and kept apart in `05_Joint_MILP/hgv_recycling_corrections_pending/`. |
| `07_MD/`, `08_Reports/` | A superseded documentation index and a pre-consolidation report draft |
| `Collaboration_v2/` | Local Git checkout of ALIFEPLAYS/FYR_code on `pb-analysis-v2`, which also holds that repository's `.git` directory. **It was not moved**: its linked worktrees, including one outside this workspace, depend on its location. It has uncommitted edits to `4_Joint_MILP/without_LCA/testjoint.py` and `run_without_lca.py`, an untracked `results_cian_fixed/` and an untracked `itemised_costs_regenerated_20261123.csv`. These were left untouched. |
| `run_logs/` | Logs written by `run_all.py`. Only this README is tracked. |
| `README_before_20261129.md` | The root README from before the eight-folder migration |

Archived scripts keep their original relative paths. Many will not run from here without path changes, and they may depend on local datasets or particular solver installations. Use the entry points in the [project overview](../07_MD/README.md) for routine work.
