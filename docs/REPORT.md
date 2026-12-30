# docdefer: technical report

Version 0.1, December 2026. The questions, splits, measures and the threshold rule were fixed in
[PROTOCOL.md](PROTOCOL.md) and committed before any page was read. Every table below is written by
`bench/tables.py` from the files in `results/`.

## 1. Question

A vision model reads an invoice and gives eight values. Some are wrong, and the wrong ones look as sure as the right
ones. On layouts the system has never seen, how many fields can it accept by itself while the error among accepted
fields stays below 2%?

The accept-or-defer method is not new. *Valid Per-Field Selective Risk Control for Document Extraction*
([arXiv 2608.14639](https://arxiv.org/abs/2608.14639)) studies it with guarantees and shows how it fails when fields of one
document are treated as independent, or when the score and the threshold are fitted on the same data. We took both
lessons. What we add is a small tool for Vietnamese invoices that runs on a laptop, and a measurement on layout
families that were kept apart.

## 2. Data

504 synthetic pages from 12 hand-written layout families with 3 templates each. The families were drawn at random into
development (3), calibration (4) and test (5). Each value carries a marker in the HTML, so the browser tells its true
place, and tilting the page moves the true box too. 40% of the pages are clean; the others are blurred, tilted, shaded,
faded or a mix. 15% of the pages lack one or two fields and 15% contradict themselves.

A field that a contradiction touches has no right value. **Accepting it always counts as an error**, also when the text
was copied perfectly.

All names are invented and playful, tax codes fail the official check digit on purpose, and every page says that it is
simulated.

## 3. Method

1. **The model.** Qwen3-VL gets the page and one prompt. A grammar forces one line of JSON with a text and a box for each
   field, or null. We keep the probability of every token.
2. **The second reader.** Tesseract reads the page after two steps: dividing by the local paper colour, which removes
   shadows, and turning the page until the text rows are level.
3. **The witnesses.** For each value: does OCR read the same text somewhere, and inside the model's box? Do simple label
   rules find the same value? Do the amounts add up? Does the amount in words agree?
4. **The place.** When OCR finds the text (similarity at least 0.8), its box is shown, else the box of the model.
5. **The decision.** Nothing found, an illegal format or a contradiction always goes to a person. The rest gets a logistic
   score with nine inputs, fitted on development pages. One threshold, chosen on calibration pages, decides.

The threshold rule starts strict and becomes looser in steps. It stops as soon as an upper bound for the error is above
the target. One bound looks at fields, the other at whole templates, because the errors of one template come together.

## 4. Results on the five test families

<!-- methods -->
<!-- /methods -->

![Error against share accepted](curve.svg)

### Other targets

"Careful" is the rule of the protocol. "Plain" takes the largest share with a calibration error at the target.

<!-- targets -->
<!-- /targets -->

### By layout family, image, content and field

<!-- family -->
<!-- /family -->

<!-- quality -->
<!-- /quality -->

<!-- kind -->
<!-- /kind -->

<!-- field -->
<!-- /field -->

### Exact match when everything is accepted

A missing field counts as right when nothing is returned. A contradicted field is never right.

<!-- exact -->
<!-- /exact -->

### Is the source region right?

Right means that the centre of the box is inside the true box and the overlap (IoU) is at least 0.3.

<!-- region -->
<!-- /region -->

### The hard reasons

<!-- blocks -->
<!-- /blocks -->

### Accepted and wrong

<!-- errors -->
<!-- /errors -->

### Choice of the model, on development pages

<!-- models -->
<!-- /models -->

### Time and memory

RTX 4060 laptop GPU (8 GB), llama.cpp b13815 with CUDA, WSL2. The GPU was not shared during a run; other CPU work was
going on.

<!-- cost -->
<!-- /cost -->
