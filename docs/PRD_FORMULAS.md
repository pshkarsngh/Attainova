# PRD Formula Specification — CO/PO Attainment

**Source of truth:** `D:\1BCS302-OOPJ.xlsx`  
**Parsed:** all 8 sheets and all formula cells.  
**Related:** [PRD.md](./PRD.md) · [Full Requirements](./PROJECT_REQUIREMENTS.md) · [Checklist](./PRD_CHECKLIST.md)

This file keeps detailed calculation rules out of the main PRD.

---

## 1. Workbook Structure

| Sheet | Purpose |
|---|---|
| `CIE-I` | Internal test 1, CO mapping, CO–PO mapping, CES counts |
| `CIE-II` | Internal test 2 |
| `CIE-III` | Internal test 3 |
| `IA` | Main calculation engine |
| `Course End Survey (CES)` | Indirect attainment |
| `CO Attainment` | Final CO attainment |
| `PO ATTAINMENT` | PO/PSO attainment |
| `Action Plan` | Gap and action report |

---

## 2. Global Configuration

From `IA`:

| Setting | Cell | Value |
|---|---|---:|
| Formative weight | `IA!AT1` | 50% |
| Summative weight | `IA!AT2` | 50% |
| Direct weight | `IA!AT3` | 90% |
| Indirect weight | `IA!AT4` | 10% |
| Target | `IA!T5` | 60% |
| Level 1 band | `IA!AX1` | 50% |
| Level 2 band | `IA!AX2` | 60% |
| Level 3 band | `IA!AX3` | 70% |
| Student count | `IA!AM4` | `='CIE-I'!R4` = 192 |

Level rule:

```text
percent < 50        -> Level 0
percent >= 70       -> Level 3
percent >= 60       -> Level 2
otherwise           -> Level 1
```

Use workbook `ROUNDUP(value, 2)` where specified.

---

## 3. CIE Total Formulas

### CIE-I

```excel
P10 = SUM(MAX(SUM(D10:F10),SUM(G10:I10)),MAX(SUM(J10:L10),SUM(M10:O10)))
```

```text
= best of Q1/Q2 + best of Q3/Q4
```

Attendance:

```excel
R10 = Q10/$R$5*100
```

### CIE-II

```excel
P10 = SUM(MAX(SUM(D10:E10),SUM(G10:H10)),MAX(SUM(J10:K10),SUM(M10:O10)))
```

```excel
R10 = Q10/$S$5*100
```

### CIE-III

```excel
L9 = SUM(MAX(SUM(D9:E9),SUM(F9:G9)),MAX(SUM(H9:I9),SUM(J9:K9)))
```

```excel
N9 = M9/$N$6*100
```

Formulas are copied down with relative row references.

---

## 4. Per-Student CO Marks in `IA`

For CO1, example row 13:

```excel
AV13 = SUMIF($D$7:$AT$7,"1",$D13:$AT13)
AW13 = SUMIFS($D$9:$AT$9,$D$7:$AT$7,"1",$D13:$AT13,">"&-1)
AX13 = ROUNDUP(IF(AW13,AV13/AW13%,0),2)
```

Meaning:

```text
obtained = marks where row 7 CO mapping = 1
max      = max marks for attempted questions of CO1
student CO % = ROUNDUP(obtained / max * 100, 2)
```

Column groups:

| CO | Sum | Max/Count | Percent |
|---|---|---|---|
| CO1 | `AV` | `AW` | `AX` |
| CO2 | `AY` | `AZ` | `BA` |
| CO3 | `BB` | `BC` | `BD` |
| CO4 | `BE` | `BF` | `BG` |
| CO5 | `BH` | `BI` | `BJ` |
| CO6 | `BK` | `BL` | `BM` |

---

## 5. Formative CO Attainment

For CO1:

```excel
AV11 = COUNTIF(AW13:AW204,">0")
AX11 = COUNTIF(AX13:AX204,">="&T5)
AX10 = IFERROR(AX11/AV11*100,0)
AX9  = IFERROR(IF(AX10<AX1,0,IF(AX10>=AX3,3,IF(AX10>=AX2,2,1))),0)
```

```text
eligible students = students with max marks > 0 for that CO
achieved students = students with student CO % >= 60
class CO % = achieved / eligible * 100
formative level = level(class CO %)
```

---

## 6. Summative Attainment

```excel
AU8  = IA!AT2
AU10 = T5/100*AU8
AU11 = IFERROR(COUNTIF(AU13:AU204,">="&AU10)/COUNT(AU13:AU204)*100,0)
AU12 = IF(AU11<AX1,0,IF(AU11>=AX3,3,IF(AU11>=AX2,2,1)))
```

```text
summative max marks = 50
summative target marks = 60% of 50 = 30
summative % = students with SEE >= 30 / students with SEE marks * 100
summative level = level(summative %)
```

`IA!AU12` is reused for every CO in `CO Attainment`.

---

## 7. Indirect / CES Attainment

Counts linked from `CIE-I` survey block:

```excel
B10 = 'CIE-I'!AD27
C10 = 'CIE-I'!AE27
...
```

Indirect percentage:

```excel
B8 = IFERROR((SUM(B10:B14)/$B$7)*100,0)
```

Indirect level:

```excel
B9 = IF(B8<IA!AX1,0,IF(B8>=IA!AX3,3,IF(B8>=IA!AX2,2,1)))
```

**Default:** implement exactly as workbook.  
**Open question:** should rating values 0–4 be weighted instead? If yes, enable a corrected mode.

---

## 8. CO Attainment Sheet

CO codes:

```excel
A9  = 'Course End Survey (CES)'!B4
...
A14 = 'Course End Survey (CES)'!G4
```

Formative level:

```excel
B9  = IF(IA!AV11,IA!AX9," ")
...
B14 = IF(IA!BK11,IA!BM9," ")
```

Summative level:

```excel
C9  = IF(IA!AV11,IA!AU12," ")
...
C14 = IF(IA!BK11,IA!AU12," ")
```

Direct total:

```excel
D9 = IFERROR(IA!$AT$2%*C9+IA!$AT$1%*B9,"")
```

```text
Total Attainment Direct = 50% * Summative + 50% * Formative
```

Indirect:

```excel
E9 = IF('Course End Survey (CES)'!B8,'Course End Survey (CES)'!B9,"")
```

Final CO:

```excel
F9 = IFERROR(ROUNDUP(IA!$AT$3%*D9+IA!$AT$4%*E9,2),"")
```

```text
Final CO Attainment = 90% * Direct + 10% * Indirect
```

Averages:

```excel
D15 = ROUNDUP(AVERAGE(D9:D14),2)
E15 = ROUNDUP(AVERAGE(E9:E14),2)
F15 = ROUNDUP(AVERAGE(F9:F14),2)
```

**Issue:** `F14` is blank in the workbook while `F9:F13` contain the formula.  
**Default:** copy the formula into `F14`.

---

## 9. PO/PSO Attainment Sheet

### Mapping

```excel
B9 = 'CIE-I'!AA19
C9 = 'CIE-I'!AB19
...
P9 = 'CIE-I'!AO19
```

Mapping levels: `0–3`.

Average mapping:

```excel
B15 = IFERROR(ROUNDUP(AVERAGE(B9:B14),2),"")
```

### Direct PO

Rows `24:29`:

```excel
B24 = 'CO Attainment'!D9
D24 = IFERROR(ROUNDUP($B$24*B9/3,2),"")
```

```text
contribution = CO Direct Attainment Level * CO–PO mapping level / 3
```

Aggregation:

```excel
D30 = SUM(D24:D29)
D31 = SUM(B9:B14)
D32 = IFERROR((D30/D31)*100,0)
D34 = IFERROR(ROUNDUP(D32*B15/100,2),"")
```

### Indirect PO

Rows `39:44`:

```excel
B39 = 'CO Attainment'!E9
D39 = IFERROR(ROUNDUP($B$39*B9/3,2),"")
```

Same aggregation pattern produces `D49:R49`.

### Final PO

```excel
B18 = D34
B19 = D49
B20 = IFERROR(ROUNDUP(IA!$AT$3%*B18+IA!$AT$4%*B19,2),"")
```

```text
Final PO Attainment = 90% * Direct PO + 10% * Indirect PO
```

Important: PO is calculated from `CO Attainment!D` and `CO Attainment!E` separately, then combined 90/10. It does not use `CO Attainment!F` directly.

---

## 10. Implementation Notes

- Store both `attainment_percent` and `attainment_level`.
- Keep weights, target, and level bands in `attainment_configs`, not in code constants.
- Store every formula input so calculations can be reproduced.
- Run a parity test against sample rows from the workbook before release.
- If a formula input is missing, block calculation with a clear reason; do not substitute zero silently.
