# Archived: ability-to-pay and total-FCE allocation methods (to 24 Nov 2026)

Only total GVA (Hartmann et al. 2026, Eq. 7) is now current; see `../../pb_allocation.py`. This folder is a snapshot of
the multi-method version taken just before it was trimmed. It matches `2b_PB_Allocation/` on Alfie's
`feature/final-pb-allocation` (a183674).

| Item | Contents |
|---|---|
| `pb_allocation.py` | Full module: `total_gva`, `ability_to_pay` (Hjalsted et al. 2021 Eq. 5), `total_fce_oosterhoff`, `ability_to_pay_fce_oosterhoff`, and legacy `total_fce*`, `total_gva_published`, `ability_to_pay_regional` |
| `tools/finalise_allocation.py` | Two-method finalisation (copy). `tools/build_ability_to_pay_weights.py` and `tools/audit_from_raw.py` are copies; both still exist live because total GVA uses their outputs |
| `tools/alternative_allocations.py`, `tools/allocation_review.py` | 19 Nov review tools (four published principles, FCE comparison) |
| `tests/` | The 63-test two-method suite and the review-tool tests |
| `results_allocation_final/` | Two-method outputs, including `pre_audit_20261119/` |
| `results_allocation_review/` | 19 Nov review outputs. The status-quo prototype output moved to `../../results_status_quo/` |
| `METHODOLOGY.md`, `FINALISATION.md` | Consolidated two-method methodology and Astra's finalisation note |
| `audit/` | Astra's independent audit of both methods (added 24 Nov 2026) |
| `tools/extract_exiobase_reference.py`, `data/exiobase_reference_2022.json` | EXIOBASE extract used only by the review tools |

## Archived reference results (two-stage climate utilisation, archived impacts)

| Method | Climate |
|---|---:|
| Total GVA (still current) | 64.90% |
| Ability to pay | 153.46% |
| Total FCE, Oosterhoff | 29.42% |

## Running

Not runnable in place. The paths assume the module sits at `07_PB/`. To reproduce, check out
`feature/final-pb-allocation` in `11_Collaboration`.
