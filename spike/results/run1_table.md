page import s: 0 spaces 6.14, 4 spaces 14.60, 16 spaces 25.11

### triage (calls x / total ms / max ms)
| call | 0 spaces | 4 spaces | 16 spaces | growth ms | per call fresh -> last |
|---|---|---|---|---|---|
| `triage.api.get` | 30x / 6562 / 351 | 32x / 15328 / 804 | 33x / 26452 / 1183 | +19890 | 218.7 -> 801.6 |
| `triage.api.open-board` | 1x / 4649 / 4649 | 1x / 11627 / 11627 | 1x / 20136 / 20136 | +15487 | 4649.0 -> 20136.0 |
| `triage.import_entries` | 1x / 4519 / 4519 | 1x / 10480 / 10480 | 1x / 16389 / 16389 | +11870 | 4519.0 -> 16389.0 |
| `triage.advance_import` | 1x / 4518 / 4518 | 1x / 10479 / 10479 | 1x / 16388 / 16388 | +11870 | 4518.0 -> 16388.0 |
| `rating.add` | 1x / 3586 / 3586 | 1x / 8380 / 8380 | 1x / 12671 / 12671 | +9085 | 3586.0 -> 12671.0 |
| `triage.merged_work` | 30x / 2513 / 136 | 32x / 5927 / 338 | 33x / 10744 / 585 | +8231 | 83.8 -> 325.6 |
| `rating.scores` | 31x / 2311 / 150 | 33x / 5165 / 285 | 34x / 8476 / 583 | +6165 | 74.5 -> 249.3 |
| `rating.worklist` | 30x / 1865 / 104 | 32x / 4559 / 279 | 33x / 7672 / 342 | +5807 | 62.2 -> 232.5 |
| `rating.get` | 30x / 1477 / 84 | 32x / 3603 / 220 | 33x / 6372 / 436 | +4895 | 49.2 -> 193.1 |
| `triage.open_scale` | 1x / 87 / 87 | 1x / 929 / 929 | 1x / 3265 / 3265 | +3178 | 87.0 -> 3265.0 |
| `ranking.next_pairs` | 30x / 647 / 36 | 32x / 1367 / 102 | 33x / 3071 / 418 | +2424 | 21.6 -> 93.1 |
| `triage.ranking_adapter.add` | 1x / 570 / 570 | 1x / 1499 / 1499 | 1x / 2668 / 2668 | +2098 | 570.0 -> 2668.0 |
| `ranking.add` | 1x / 570 / 570 | 1x / 1499 / 1499 | 1x / 2668 / 2668 | +2098 | 570.0 -> 2668.0 |
| `rating.open_scale` | 1x / 48 / 48 | 1x / 457 / 457 | 1x / 1637 / 1637 | +1589 | 48.0 -> 1637.0 |
| `rating.allow_kind` | 1x / 23 / 23 | 1x / 434 / 434 | 1x / 1562 / 1562 | +1539 | 23.0 -> 1562.0 |
| `ranking.standings` | 31x / 419 / 21 | 33x / 878 / 53 | 34x / 1468 / 69 | +1049 | 13.5 -> 43.2 |
| `triage.after_import` | 1x / 171 / 171 | 1x / 266 / 266 | 1x / 649 / 649 | +478 | 171.0 -> 649.0 |
| `triage.api.bridge` | 1x / 150 / 150 | 1x / 242 / 242 | 1x / 585 / 585 | +435 | 150.0 -> 585.0 |
| `attitudes.declare` | 1x / 5 / 5 | 1x / 135 / 135 | 1x / 333 / 333 | +328 | 5.0 -> 333.0 |
| `attitudes.subject` | 30x / 175 / 10 | 30x / 307 / 16 | 30x / 364 / 17 | +189 | 5.8 -> 12.1 |
| `triage.ranking_adapter.open` | 1x / 35 / 35 | 1x / 80 / 80 | 1x / 146 / 146 | +111 | 35.0 -> 146.0 |

### attitudes (calls x / total ms / max ms)
| call | 0 spaces | 4 spaces | 16 spaces | growth ms | per call fresh -> last |
|---|---|---|---|---|---|
| `attitudes.api.declare` | 3x / 10 / 4 | 3x / 399 / 145 | 3x / 996 / 338 | +986 | 3.3 -> 332.0 |
| `attitudes.api.subject` | 94x / 622 / 14 | 94x / 1206 / 27 | 94x / 1597 / 32 | +975 | 6.6 -> 17.0 |

### rating (calls x / total ms / max ms)
| call | 0 spaces | 4 spaces | 16 spaces | growth ms | per call fresh -> last |
|---|---|---|---|---|---|
| `rating-to-attitudes.get` | 3629x / 5279 / 14 | 3803x / 14038 / 124 | 3863x / 25396 / 327 | +20117 | 1.5 -> 6.6 |
| `rating.api.get` | 91x / 4500 / 127 | 97x / 10895 / 220 | 100x / 19042 / 507 | +14542 | 49.5 -> 190.4 |
| `rating.api.add` | 1x / 3585 / 3585 | 1x / 8379 / 8379 | 1x / 12670 / 12670 | +9085 | 3585.0 -> 12670.0 |
| `rating-to-attitudes.current` | 498x / 3192 / 22 | 546x / 6704 / 151 | 612x / 10470 / 49 | +7278 | 6.4 -> 17.1 |
| `rating.api.scores` | 31x / 2277 / 148 | 33x / 5123 / 284 | 34x / 8433 / 582 | +6156 | 73.5 -> 248.0 |
| `rating.api.worklist` | 30x / 1833 / 102 | 32x / 4515 / 278 | 33x / 7631 / 340 | +5798 | 61.1 -> 231.2 |
| `rating.api.cells` | 30x / 1833 / 102 | 32x / 4515 / 278 | 33x / 7631 / 340 | +5798 | 61.1 -> 231.2 |
| `rating.api.open_scale` | 1x / 47 / 47 | 1x / 456 / 456 | 1x / 1636 / 1636 | +1589 | 47.0 -> 1636.0 |
| `rating.api.allow_kind` | 1x / 21 / 21 | 1x / 433 / 433 | 1x / 1561 / 1561 | +1540 | 21.0 -> 1561.0 |
| `rating-to-attitudes.declare` | 2x / 10 / 6 | 2x / 274 / 150 | 2x / 675 / 339 | +665 | 5.0 -> 337.5 |
| `rating-to-attitudes.state` | 34x / 361 / 21 | 34x / 739 / 41 | 34x / 943 / 49 | +582 | 10.6 -> 27.7 |
| `rating-to-attitudes.subject` | 33x / 370 / 18 | 33x / 750 / 44 | 33x / 862 / 41 | +492 | 11.2 -> 26.1 |
| `rating.changes.changed` | 85x / 294 / 34 | 85x / 534 / 63 | 85x / 678 / 115 | +384 | 3.5 -> 8.0 |
| `rating-to-attitudes.changed_spaces` | 85x / 226 / 10 | 85x / 400 / 15 | 85x / 448 / 15 | +222 | 2.7 -> 5.3 |

### ranking (calls x / total ms / max ms)
| call | 0 spaces | 4 spaces | 16 spaces | growth ms | per call fresh -> last |
|---|---|---|---|---|---|
| `ranking.api.next_pairs` | 30x / 614 / 34 | 32x / 1323 / 101 | 33x / 3032 / 417 | +2418 | 20.5 -> 91.9 |
| `ranking.changes.changed` | 85x / 318 / 24 | 85x / 929 / 37 | 85x / 2423 / 94 | +2105 | 3.7 -> 28.5 |
| `ranking.api.add` | 1x / 568 / 568 | 1x / 1497 / 1497 | 1x / 2666 / 2666 | +2098 | 568.0 -> 2666.0 |
| `ranking-to-attitudes.current` | 129x / 826 / 15 | 137x / 1527 / 36 | 141x / 2575 / 323 | +1749 | 6.4 -> 18.3 |
| `ranking.api.standings` | 31x / 384 / 20 | 33x / 823 / 51 | 34x / 1419 / 66 | +1035 | 12.4 -> 41.7 |
| `ranking-to-attitudes.state` | 32x / 236 / 10 | 32x / 569 / 25 | 32x / 886 / 43 | +650 | 7.4 -> 27.7 |
| `ranking-to-attitudes.drafts` | 30x / 181 / 12 | 32x / 384 / 26 | 33x / 808 / 349 | +627 | 6.0 -> 24.5 |
| `ranking-to-attitudes.subject` | 31x / 258 / 12 | 31x / 604 / 26 | 31x / 806 / 35 | +548 | 8.3 -> 26.0 |
| `ranking-to-attitudes.changed_spaces` | 85x / 225 / 11 | 85x / 323 / 16 | 85x / 610 / 23 | +385 | 2.6 -> 7.2 |
| `ranking-to-attitudes.get` | 33x / 68 / 4 | 33x / 163 / 11 | 33x / 274 / 20 | +206 | 2.1 -> 8.3 |

### deliberation (calls x / total ms / max ms)
| call | 0 spaces | 4 spaces | 16 spaces | growth ms | per call fresh -> last |
|---|---|---|---|---|---|
| `deliberation.attitudeschanged.changed` | 86x / 279 / 11 | 86x / 437 / 15 | 86x / 558 / 21 | +279 | 3.2 -> 6.5 |
| `deliberation-to-attitudes.changed_spaces` | 86x / 244 / 11 | 86x / 401 / 14 | 86x / 516 / 20 | +272 | 2.8 -> 6.0 |
