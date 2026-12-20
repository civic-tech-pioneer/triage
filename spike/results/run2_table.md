page import s: 0 spaces 8.06, 16 spaces 29.69

### triage (calls x / total ms / max ms)
| call | 0 spaces | 16 spaces | growth ms | per call fresh -> last |
|---|---|---|---|---|
| `triage.api.get` | 30x / 8518 / 462 | 35x / 31531 / 1616 | +23013 | 283.9 -> 900.9 |
| `triage.api.open-board` | 1x / 6349 / 6349 | 1x / 23190 / 23190 | +16841 | 6349.0 -> 23190.0 |
| `triage.import_entries` | 1x / 6173 / 6173 | 1x / 18943 / 18943 | +12770 | 6173.0 -> 18943.0 |
| `triage.advance_import` | 1x / 6173 / 6173 | 1x / 18941 / 18941 | +12768 | 6173.0 -> 18941.0 |
| `rating.add` | 1x / 4813 / 4813 | 1x / 15257 / 15257 | +10444 | 4813.0 -> 15257.0 |
| `triage.merged_work` | 30x / 3181 / 164 | 35x / 11860 / 554 | +8679 | 106.0 -> 338.9 |
| `rating.scores` | 31x / 2950 / 235 | 36x / 10235 / 860 | +7285 | 95.2 -> 284.3 |
| `rating.worklist` | 30x / 2506 / 139 | 35x / 9158 / 454 | +6652 | 83.5 -> 261.7 |
| `rating.get` | 30x / 2111 / 177 | 35x / 8624 / 516 | +6513 | 70.4 -> 246.4 |
| `triage.open_scale` | 1x / 116 / 116 | 1x / 3749 / 3749 | +3633 | 116.0 -> 3749.0 |
| `ranking.next_pairs` | 30x / 674 / 48 | 35x / 2700 / 118 | +2026 | 22.5 -> 77.1 |
| `rating.open_scale` | 1x / 38 / 38 | 1x / 1844 / 1844 | +1806 | 38.0 -> 1844.0 |
| `rating.allow_kind` | 1x / 59 / 59 | 1x / 1828 / 1828 | +1769 | 59.0 -> 1828.0 |
| `triage.ranking_adapter.add` | 1x / 820 / 820 | 1x / 2270 / 2270 | +1450 | 820.0 -> 2270.0 |
| `ranking.add` | 1x / 820 / 820 | 1x / 2270 / 2270 | +1450 | 820.0 -> 2270.0 |
| `ranking.standings` | 31x / 520 / 38 | 36x / 1714 / 85 | +1194 | 16.8 -> 47.6 |
| `triage.after_import` | 1x / 256 / 256 | 1x / 949 / 949 | +693 | 256.0 -> 949.0 |
| `triage.api.bridge` | 1x / 236 / 236 | 1x / 861 / 861 | +625 | 236.0 -> 861.0 |
| `attitudes.declare` | 1x / 4 / 4 | 1x / 327 / 327 | +323 | 4.0 -> 327.0 |
| `attitudes.subject` | 30x / 266 / 13 | 30x / 429 / 41 | +163 | 8.9 -> 14.3 |
| `triage.ranking_adapter.open` | 1x / 53 / 53 | 1x / 168 / 168 | +115 | 53.0 -> 168.0 |
| `triage.test_top` | 1x / 19 / 19 | 1x / 85 / 85 | +66 | 19.0 -> 85.0 |
| `triage.open_and_bridge` | 1x / 17 / 17 | 1x / 81 / 81 | +64 | 17.0 -> 81.0 |
| `rating.scales` | 1x / 18 / 18 | 1x / 75 / 75 | +57 | 18.0 -> 75.0 |
| `triage.state.board` | 37x / 10 / 1 | 42x / 46 / 2 | +36 | 0.3 -> 1.1 |
| `triage.state.update` | 34x / 17 / 0 | 34x / 36 / 1 | +19 | 0.5 -> 1.1 |

### attitudes (calls x / total ms / max ms)
| call | 0 spaces | 16 spaces | growth ms | per call fresh -> last |
|---|---|---|---|---|
| `host.get.access.bytes` | 6035x / 18749 / 3 | 6721x / 191461 / 28 | +172712 | 3.1 -> 28.5 |
| `host.get.access` | 6035x / 1789 / 2 | 6721x / 18829 / 7 | +17040 | 0.3 -> 2.8 |
| `host.get.space.bytes` | 827x / 31964 / 54 | 1090x / 47452 / 76 | +15488 | 38.7 -> 43.5 |
| `attitudes.api.get` | 3717x / 1400 / 2 | 3988x / 12108 / 8 | +10708 | 0.4 -> 3.0 |
| `attitudes.api.current` | 630x / 3290 / 14 | 786x / 10031 / 28 | +6741 | 5.2 -> 12.8 |
| `host.get.space` | 827x / 2935 / 12 | 1090x / 5158 / 14 | +2223 | 3.5 -> 4.7 |
| `attitudes.api.declare` | 3x / 11 / 5 | 3x / 1055 / 396 | +1044 | 3.7 -> 351.7 |
| `attitudes.decode_state` | 20373x / 375 / 0 | 21542x / 1191 / 4 | +816 | 0.0 -> 0.1 |
| `attitudes.api.subject` | 94x / 774 / 20 | 94x / 1553 / 38 | +779 | 8.2 -> 16.5 |
| `attitudes.api.changed_spaces` | 256x / 98 / 0 | 256x / 831 / 6 | +733 | 0.4 -> 3.2 |
| `attitudes.api.state` | 66x / 563 / 17 | 66x / 1289 / 34 | +726 | 8.5 -> 19.5 |
| `host.get.index.bytes` | 422x / 48 / 0 | 422x / 296 / 0 | +248 | 0.1 -> 0.7 |
| `attitudes.api.drafts` | 31x / 153 / 8 | 36x / 401 / 21 | +248 | 4.9 -> 11.1 |
| `host.get.subject.bytes` | 13095x / 2998 / 0 | 13366x / 3146 / 0 | +148 | 0.2 -> 0.2 |
| `host.get.subject` | 13189x / 354 / 0 | 13460x / 420 / 0 | +66 | 0.0 -> 0.0 |
| `host.get.index` | 422x / 9 / 0 | 422x / 43 / 1 | +34 | 0.0 -> 0.1 |

### rating (calls x / total ms / max ms)
| call | 0 spaces | 16 spaces | growth ms | per call fresh -> last |
|---|---|---|---|---|
| `rating-to-attitudes.get` | 3677x / 7889 / 23 | 3954x / 32014 / 400 | +24125 | 2.1 -> 8.1 |
| `rating.api.get` | 91x / 6194 / 203 | 106x / 24173 / 735 | +17979 | 68.1 -> 228.0 |
| `rating.api.add` | 1x / 4812 / 4812 | 1x / 15255 / 15255 | +10443 | 4812.0 -> 15255.0 |
| `rating-to-attitudes.current` | 498x / 3742 / 29 | 636x / 12287 / 333 | +8545 | 7.5 -> 19.3 |
| `rating.api.scores` | 31x / 2922 / 234 | 36x / 10199 / 858 | +7277 | 94.3 -> 283.3 |
| `rating.api.cells` | 30x / 2476 / 137 | 35x / 9122 / 453 | +6646 | 82.5 -> 260.6 |
| `rating.api.worklist` | 30x / 2477 / 137 | 35x / 9122 / 453 | +6645 | 82.6 -> 260.6 |
| `rating.api.open_scale` | 1x / 37 / 37 | 1x / 1843 / 1843 | +1806 | 37.0 -> 1843.0 |
| `rating.api.allow_kind` | 1x / 57 / 57 | 1x / 1827 / 1827 | +1770 | 57.0 -> 1827.0 |
| `rating-to-attitudes.declare` | 2x / 15 / 10 | 2x / 742 / 403 | +727 | 7.5 -> 371.0 |
| `rating-to-attitudes.state` | 34x / 374 / 19 | 34x / 935 / 53 | +561 | 11.0 -> 27.5 |
| `rating-to-attitudes.subject` | 33x / 392 / 28 | 33x / 930 / 49 | +538 | 11.9 -> 28.2 |
| `rating.changes.changed` | 85x / 347 / 49 | 85x / 773 / 78 | +426 | 4.1 -> 9.1 |
| `rating-to-attitudes.changed_spaces` | 85x / 268 / 13 | 85x / 572 / 20 | +304 | 3.2 -> 6.7 |
| `rating.api.scales` | 1x / 17 / 17 | 1x / 74 / 74 | +57 | 17.0 -> 74.0 |

### ranking (calls x / total ms / max ms)
| call | 0 spaces | 16 spaces | growth ms | per call fresh -> last |
|---|---|---|---|---|
| `ranking.changes.changed` | 85x / 285 / 29 | 85x / 2942 / 109 | +2657 | 3.4 -> 34.6 |
| `ranking.api.next_pairs` | 30x / 646 / 47 | 35x / 2628 / 105 | +1982 | 21.5 -> 75.1 |
| `ranking-to-attitudes.current` | 129x / 965 / 29 | 149x / 2580 / 39 | +1615 | 7.5 -> 17.3 |
| `ranking.api.add` | 1x / 818 / 818 | 1x / 2267 / 2267 | +1449 | 818.0 -> 2267.0 |
| `ranking.api.standings` | 31x / 492 / 37 | 36x / 1665 / 84 | +1173 | 15.9 -> 46.2 |
| `ranking-to-attitudes.changed_spaces` | 85x / 196 / 13 | 85x / 815 / 30 | +619 | 2.3 -> 9.6 |
| `ranking-to-attitudes.state` | 32x / 354 / 21 | 32x / 772 / 40 | +418 | 11.1 -> 24.1 |
| `ranking-to-attitudes.drafts` | 30x / 206 / 18 | 35x / 570 / 34 | +364 | 6.9 -> 16.3 |
| `ranking-to-attitudes.subject` | 31x / 341 / 17 | 31x / 644 / 33 | +303 | 11.0 -> 20.8 |
| `ranking-to-attitudes.get` | 33x / 115 / 8 | 33x / 260 / 20 | +145 | 3.5 -> 7.9 |
| `ranking.api.open_ranking` | 1x / 29 / 29 | 1x / 106 / 106 | +77 | 29.0 -> 106.0 |
| `ranking.api.choose_prior` | 1x / 21 / 21 | 1x / 60 / 60 | +39 | 21.0 -> 60.0 |

### deliberation (calls x / total ms / max ms)
| call | 0 spaces | 16 spaces | growth ms | per call fresh -> last |
|---|---|---|---|---|
| `deliberation.attitudeschanged.changed` | 86x / 307 / 11 | 86x / 684 / 24 | +377 | 3.6 -> 8.0 |
| `deliberation-to-attitudes.changed_spaces` | 86x / 282 / 10 | 86x / 648 / 24 | +366 | 3.3 -> 7.5 |
