# Independent second-labeller protocol

**Status: AWAITING INDEPENDENT HUMAN INPUT.** Everything a labeller needs is prepared and tested. No
second labeller has labelled the corpus. No agreement figure exists, and none will be reported until real
labels are returned.

## Purpose

The benchmark labels (`benchmark/manifest.json`) were written by the same person who wrote the FLARE
detectors. A second, independent labeller checks whether the labels themselves are reproducible. This
supports RO2 (are the category boundaries clear enough for two people to apply them the same way?)
and RO3 (are the metrics measured against defensible ground truth?).

## Who can be the second labeller

- Reads Solidity fluently and understands ETH transfers, `delegatecall`, ERC-20 return values and
  state machines (for example a final-year CS student who has completed a smart-contract course, or a
  practising Solidity developer or auditor).
- Has not worked on FLARE, has not seen the benchmark folder, and has not discussed the labels with
  the owner.
- Agrees in writing to work alone and to not use analysis tools or AI assistants for the labelling.
- Is a real, named person whose participation the owner can evidence (email or signed note). An AI
  model, including the one that built FLARE, cannot be the second labeller.

## Preparing the package (coordinator)

```bash
python research/annotation/package.py build /path/to/outbox/flare-labelling
```

This writes `flare-labelling/` (33 files renamed C01–C33 in a fixed shuffled order; all comments
removed because the corpus comments state the intended label; every contract, library and interface
renamed `Unit1`, `Unit2`, … because names such as `BoundedLottery` or `PauseOnly` hint at it;
`INSTRUCTIONS.md`; empty `labels.csv`)
and `coordinator-key.json` **next to** the folder. Send only the folder. Keep the key.
`tests/test_annotation_package.py` checks that no comment, label word or original contract name reaches
the package and that the key stays outside it; every package file was checked to still compile and
analyse. **Known limit of the blinding:** function and variable names (for example `withdraw`,
`unpause`, `rescue`) are kept, because they are code the labeller must read; a reviewer can still infer
intent from them, as they would in a real audit.

## Labelling (second labeller)

Follow `research/annotation/INSTRUCTIONS.md`: for each contract choose `vulnerable` + category,
`safe` + category (look-alike), or `clean`, with confidence and a one-line rationale. Expected effort:
one to three hours.

## Agreement (coordinator, after labels are returned)

```bash
python research/annotation/package.py agree coordinator-key.json returned/labels.csv
```

Reports:
- raw agreement and Cohen's kappa on the three-way label (vulnerable / safe / clean);
- per category, Cohen's kappa on "vulnerable for this category: yes/no";
- every disagreement, with both labels.

Cohen's kappa is used because there are exactly two raters labelling the same items with nominal
categories. With 33 items and 3 positives per category, per-category kappa is unstable; report it with
the counts, not alone. Interpretation bands (Landis and Koch) are descriptive only.

## Disagreements

1. The coordinator lists each disagreement without saying which label is "right".
2. Both labellers write a short reason. If one accepts the other's reason, record the resolved label
   and who changed.
3. Unresolved cases stay listed as disagreements in the MRP.
4. **The frozen corpus and `blind-1` results are never edited.** If labels change, a new labels file is
   published alongside and the benchmark is re-scored as a separate, clearly named analysis.

## Recording

Store the returned `labels.csv`, the agreement report and the labeller's participation note under
`research/annotation/round-1/` (create it when the labels arrive) and cite them in the MRP.
