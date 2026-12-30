# Repeat the evaluation

Needs `pip install -e ".[bench,dev]"`, `playwright install chromium-headless-shell`, the models and the llama.cpp build under
`models/` (see `run_vlm.py` for the names) and `models/tessdata/vie.traineddata`. Run from the top folder:

```bash
export PYTHONPATH=. OMP_THREAD_LIMIT=1
python bench/generate.py                                   # 504 pages; `data/` holds the truth and a hash per page
for p in dev calib test; do python bench/run_ocr.py --part $p; done
for p in dev calib test; do python bench/run_vlm.py --part $p --model 4b-q4; done    # GPU, about an hour
for p in dev calib test; do python bench/collect.py --part $p --model 4b-q4; done
python bench/calibrate.py --model 4b-q4                    # weights and thresholds, never opens the test part
python bench/evaluate.py --model 4b-q4 --part test
python bench/tables.py
```

`results/` already holds the OCR words, the raw model answers and all later files, so the last four commands also work
without a GPU. The page pictures are not in the repository (70 MB). Other fonts or another browser version may give slightly
different pictures; then the hashes in `data/` differ.

For the public reference point put the CORD-v2 test file at `models/cord/test.parquet` and run `cord.py`,
`run_vlm.py --part cord`, `cord_eval.py` and `evaluate.py --part cord`.

`python bench/precise.py run` and `report` repeat the side check on rounded probabilities (development pages only).
