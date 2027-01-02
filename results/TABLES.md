# All tables

Made by `bench/tables.py` from the files in this folder.

## methods

| Method | Fields accepted | Error among accepted | 95% interval | Wrong |
|---|---:|---:|---:|---:|
| OCR and rules, accept everything found | 76.3% | 17.7% | 11.3 to 24.5 | 227 of 1282 |
| OCR and rules, threshold on OCR confidence | 0% | – | – | accepts nothing |
| Vision model, accept everything found | 99.3% | 23.7% | 20.8 to 27.1 | 396 of 1668 |
| Vision model, threshold on its own probability | 0% | – | – | accepts nothing |
| **docdefer** | 73.9% | 1.9% | 1.0 to 3.0 | 24 of 1242 |
| docdefer, plain threshold (2.5% coverage steps) | 73.9% | 1.9% | 1.0 to 3.0 | 24 of 1242 |
| docdefer, plain threshold (all calibration cutoffs) | 74.6% | 2.6% | 1.4 to 3.8 | 32 of 1254 |

## targets

| Target and rule | Fields accepted | Error among accepted | 95% interval | Wrong |
|---|---:|---:|---:|---:|
| 1%, careful | 71.8% | 1.6% | 0.7 to 2.7 | 19 of 1206 |
| 1%, plain | 73.9% | 1.9% | 1.0 to 3.0 | 24 of 1242 |
| 2%, careful | 73.9% | 1.9% | 1.0 to 3.0 | 24 of 1242 |
| 2%, plain | 73.9% | 1.9% | 1.0 to 3.0 | 24 of 1242 |
| 5%, careful | 73.9% | 1.9% | 1.0 to 3.0 | 24 of 1242 |
| 5%, plain | 76.1% | 3.8% | 2.4 to 5.3 | 49 of 1278 |

## exact

| Field | OCR and rules | Vision model |
|---|---:|---:|
| `seller_name` | 43.8% | 39.5% |
| `seller_tax_id` | 80.5% | 84.8% |
| `invoice_no` | 76.2% | 79.5% |
| `invoice_date` | 73.8% | 99.0% |
| `buyer_name` | 63.3% | 31.0% |
| `subtotal` | 75.2% | 92.4% |
| `vat_amount` | 63.8% | 93.8% |
| `total` | 36.7% | 91.4% |
| all | 64.2% | 76.4% |

## region

| Box | Values | Right region | IoU at least 0.5 |
|---|---:|---:|---:|
| final box | 1612 | 94.4% | 86.5% |
| model box | 1612 | 75.9% | 64.0% |
| rules box | 1250 | 90.1% | 89.0% |
| accepted, final box | 1227 | 96.3% | 87.1% |

## blocks

| Hard reason | Fields sent to a person | Really wrong or contradictory |
|---|---:|---:|
| tax code closer to the buyer | 7 | 1 |
| amount in words differs | 6 | 5 |
| two invoice numbers | 8 | 7 |
| amounts do not add up | 48 | 33 |
| the model found nothing | 12 | 0 |
| illegal format | 60 | 60 |

## cost

| Step | Median | 95th percentile |
|---|---:|---:|
| Vision model, seconds per page | 6.5 | 7.0 |
| OCR on one CPU core, seconds per page (8 at a time) | 2.8 | 4.8 |
| GPU memory used by the model, MB | 4395 | 4401 (highest) |

## errors

| Page | Field | Accepted | Right | Page kind | Quality |
|---|---:|---:|---:|---:|---:|
| landscape-0-06 | `invoice_no` | HD-526007 | None | missing | mix |
| landscape-1-04 | `invoice_no` | 0008700 | 00008700 | normal | clean |
| landscape-2-11 | `invoice_no` | HD-721976 | None | missing | clean |
| side_panel-0-05 | `total` | 17.442.600 | none is right | contradiction: words | tilt |
| side_panel-1-03 | `total` | 17.355.600 | none is right | contradiction: words | blur |
| side_panel-1-08 | `buyer_name` | Công ty Cổ phần Ốc Chạy Bến | công ty cổ phần ốc chạy bền | normal | mix |
| side_panel-2-04 | `buyer_name` | Người mua hàng: Phạm Ngọc Mẫu | phạm ngọc mẫu | normal | clean |
| side_panel-2-09 | `vat_amount` | 2,110,600 | None | missing | clean |
| transport-0-02 | `invoice_no` | VD470936445 | None | missing | contrast |
| transport-0-03 | `subtotal` | 18.162.900 | None | missing | contrast |
| transport-1-00 | `seller_name` | Công ty Cổ phần Mèo Đội | công ty cổ phần mèo đội nón | normal | mix |
| transport-1-02 | `total` | 2.697.030 | none is right | contradiction: words | clean |
| transport-1-04 | `seller_name` | Công ty Cổ phần Cá Chạy | công ty cổ phần cá chạy bền | normal | tilt |
| transport-1-04 | `invoice_no` | VD846272614 | 0014827 | normal | tilt |
| transport-1-06 | `invoice_no` | VD548127803 | None | missing | shadow |
| transport-1-12 | `invoice_no` | VD053385078 | None | missing | clean |
| utility-2-03 | `vat_amount` | 354,340 | 354240 | normal | blur |
| utility-2-03 | `total` | 4,782,340 | 4782240 | normal | blur |
| utility-2-06 | `buyer_name` | PX171410207 | None | missing | mix |
| utility-2-10 | `buyer_name` | PX055949536 | None | missing | tilt |
| vat_classic-0-02 | `invoice_no` | 1C26TGD | None | missing | clean |
| vat_classic-0-13 | `buyer_name` | Câu lạc bộ Ốc Quên Chia Khóa | câu lạc bộ ốc quên chìa khóa | contradiction: words | blur |
| vat_classic-0-13 | `total` | 8.573.775 | none is right | contradiction: words | blur |
| vat_classic-2-03 | `subtotal` | 156.367.800 | None | missing | clean |

## family

| Test family | Fields | Error, accept everything | docdefer accepts | Error among accepted | Wrong |
|---|---:|---:|---:|---:|---:|
| landscape | 336 | 17.9% | 80.1% | 1.1% | 3 of 269 |
| side_panel | 336 | 26.0% | 72.3% | 2.1% | 5 of 243 |
| transport | 336 | 23.3% | 71.7% | 3.3% | 8 of 241 |
| utility | 336 | 29.6% | 68.8% | 1.7% | 4 of 231 |
| vat_classic | 336 | 21.9% | 76.8% | 1.6% | 4 of 258 |

## quality

| Image | Fields | Error, accept everything | docdefer accepts | Error among accepted | Wrong |
|---|---:|---:|---:|---:|---:|
| blur | 168 | 31.0% | 67.3% | 4.4% | 5 of 113 |
| clean | 752 | 22.6% | 75.4% | 1.4% | 8 of 567 |
| contrast | 224 | 20.3% | 77.2% | 1.2% | 2 of 173 |
| mix | 112 | 24.1% | 71.4% | 5.0% | 4 of 80 |
| shadow | 264 | 23.5% | 74.6% | 0.5% | 1 of 197 |
| tilt | 160 | 26.4% | 70.0% | 3.6% | 4 of 112 |

## kind

| Page content | Fields | Error, accept everything | docdefer accepts | Error among accepted | Wrong |
|---|---:|---:|---:|---:|---:|
| missing | 176 | 25.6% | 69.3% | 9.0% | 11 of 122 |
| normal | 1312 | 20.8% | 76.8% | 0.8% | 8 of 1008 |
| sum | 64 | 56.2% | 39.1% | 0.0% | 0 of 25 |
| twice | 56 | 33.9% | 64.3% | 0.0% | 0 of 36 |
| words | 72 | 36.1% | 70.8% | 9.8% | 5 of 51 |

## field

| Field | Fields | Error, accept everything | docdefer accepts | Error among accepted | Wrong |
|---|---:|---:|---:|---:|---:|
| buyer_name | 210 | 69.4% | 27.1% | 8.8% | 5 of 57 |
| invoice_date | 210 | 1.0% | 98.6% | 0.0% | 0 of 207 |
| invoice_no | 210 | 20.8% | 81.4% | 4.7% | 8 of 171 |
| seller_name | 210 | 60.5% | 31.9% | 3.0% | 2 of 67 |
| seller_tax_id | 210 | 15.5% | 80.0% | 0.0% | 0 of 168 |
| subtotal | 210 | 7.6% | 92.4% | 1.0% | 2 of 194 |
| total | 210 | 8.6% | 89.5% | 2.7% | 5 of 188 |
| vat_amount | 210 | 6.3% | 90.5% | 1.1% | 2 of 190 |

## models

| Model | Exact match | Names | Amounts | Seconds per page |
|---|---:|---:|---:|---:|
| 2b-q8 | 75.0% | 32.1% | 84.7% | 4.6 |
| 4b-q4 | 78.0% | 40.1% | 87.8% | 6.7 |

## cord

| Method | Fields accepted | Error among accepted | 95% interval | Wrong |
|---|---:|---:|---:|---:|
| OCR and rules, accept everything found | 0% | – | – | accepts nothing |
| OCR and rules, threshold on OCR confidence | 0% | – | – | accepts nothing |
| Vision model, accept everything found | 31.5% | 17.6% | 8.6 to 28.2 | 16 of 91 |
| Vision model, threshold on its own probability | 0% | – | – | accepts nothing |
| **docdefer** | 22.8% | 13.6% | 5.6 to 23.2 | 9 of 66 |
| docdefer, plain threshold (2.5% coverage steps) | 22.8% | 13.6% | 5.6 to 23.2 | 9 of 66 |

## precise

| Wrong among | Four decimals, as stored | Every digit |
|---|---:|---:|
| surest 10% | 27 of 552 (4.9%) | 2 of 153 (1.3%) |
| surest 20% | 27 of 552 (4.9%) | 10 of 270 (3.7%) |
| surest 30% | 27 of 552 (4.9%) | 14 of 323 (4.3%) |
| surest 40% | 27 of 552 (4.9%) | 18 of 398 (4.5%) |
| surest 50% | 27 of 552 (4.9%) | 24 of 496 (4.8%) |
| fields at exactly 100% | 552 | 153 |

## precisetext

The stored probabilities are rounded, which ties many fields at 100% and hurts this baseline. On 126 development pages we asked again and kept every digit. The surest 153 of 990 values then had 1.3% errors instead of 4.9% among the 552 tied ones, but the surest 270 already had 3.7%. So exact probabilities might let this baseline accept a small share of the fields, not nothing.

## headline

**On five layout families it had never seen, docdefer accepted 73.9% of the fields by itself, and 1.9% of those were wrong** (24 of 1242, 95% interval 1.0 to 3.0). Accepting every answer of the same model would give 23.7% wrong. The target of 2% was met, but only just: the interval reaches above it.

## sure

Of 1079 values that the model gave with a probability of at least 99%, 80 were wrong or contradicted (7.4%). It was sure about the characters, not about the field.

## failed

- **Missing fields.** 11 of the 24 accepted errors are on pages where a field is missing. The model then takes a neighbour, such as a waybill or contract number. OCR reads the same number and agrees, because the number is really there.
- **The model's own probability.** On the calibration pages even the strictest step accepted 676 fields with 37 errors (5.5%), so no threshold on it reached 2%.
- **Names.** The model copied only 35.2% of the names exactly. 231 of 269 wrong names differ only in Vietnamese marks. docdefer sends 70.5% of the names to a person.
- **Amounts in words.** 4 of 9 pages where the words and the figures differ were not noticed, because OCR could not read the words well enough.
- **A 1% target.** The threshold for 1% gave 1.6% on the new families.
- **Two invoice numbers.** On the calibration pages 42 of 50 such alarms were false. They cost time, not correctness.
- **Labels copied with the value.** 58 of 60 illegal values were a label and the value together, such as "MST: 0312…". They go to a person although the digits may be right.

## cordtext

The set has 100 real photos of Indonesian receipts. After leaving out 11 labels, we scored 289 amount slots on 99 photos. With nothing changed, docdefer accepted 22.8% of the scored slots and 13.6% of those were wrong (9 of 66). In all of these errors the receipt has no such field and the tool returned another amount, usually the total as the amount before tax; no accepted value was wrong when the field exists. The model also returned nothing for 115 of 192 labelled amounts. **The threshold does not travel to another country and a real camera.**
