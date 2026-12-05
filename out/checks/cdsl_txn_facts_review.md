# CDSL `cdsl_txn_charges_cr` staged facts: source review

Reviewed 2026-12-05. Read-only check of `seed/cdsl_facts.json` (8 facts, Q3 FY25 to Q2 FY27, Rs crore). Nothing was edited, committed or pushed to Supabase.

## Method
- Matched each cited NSE PDF by filename and sha256 prefix.
  - Q1 FY26, Q2 FY26 and Q3 FY26 decks: found in `/Users/abhishekbiyani/Documents/Tusk Claude/CDSL/` under the NSE filenames.
  - Q2 FY26, Q3 FY26, Q4 FY26 and Q2 FY27 decks: found in `data/raw/cdsl/*_InvestorPPT_web.pdf`, with the same sha256.
  - Q1 FY27 deck (sha 3923fe1b0b46c992…): not available locally. Downloaded from the cited nsearchives URL to `/private/tmp/claude-501/s/998673832222/scratchpad/cdsl_decks/q1fy27.pdf`. Its full sha256 is 3923fe1b0b46c992b835ec548887a2c3dc4102fdb03884ceb339803f5426953e, which matches the prefix. The local `CDSL_Q1FY27_InvestorPPT_web.pdf` (sha 05d45b6d…) is a different file but has identical text on the chart page.
- Text came from `pdftotext -layout` on PDF page 18 of each cited deck. The printed slide number on that page is 17.
- The page holds the "Financial performance (Standalone)" stacked income chart. Its legend lists Annual Issuer Income, Transactions Charges, IPO / CA Income, Dividend and Other Income. The Q2 FY27 deck adds Investment Income.
- In the stack, Annual Issuer Income is the bottom segment and Transactions Charges sits directly above it. This order holds in every deck. For example, the Q1 FY26 dividend of 62 is shown in the 4th segment, and the footnote also gives that dividend as ₹62 crore.
- "Line text" below is the column's segment values as printed, from bottom to top, followed by the bar-top total.

## Results

| Quarter | Fact | Document (sha prefix) | Page | Line text as printed (bottom→top = total) | Match | Other decks' values | Notes |
|---|---|---|---|---|---|---|---|
| Q3 FY25 | 59 | CDSL_26072025144746_IntimationInvestorPresentation.pdf (16e6a383b0ba2804) | 18 (slide 17) | Q3FY25: 81 / **59** / 58 / 37 = 235 | yes | Q3FY25 deck p16: 59; Q4FY25 deck p16: 59; Q2FY26 deck: 59; Q3FY26 deck: 59 | The sum holds: 81+59+58+37 = 235 |
| Q4 FY25 | 49 | same Q1FY26 deck | 18 | Q4FY25: 87 / **49** / 25 / 44 = 205 | yes | Q4FY25 deck p16: 49; Q2FY26 deck: 49; Q3FY26 deck: 49; Q4FY26 deck: 49 | The sum holds. `source_ref` omits the sha but cites the same file. |
| Q1 FY26 | 62 | same Q1FY26 deck | 18 | Q1FY26: 114 / **62** / 21 / 62 / 53 = 312 | yes | Q1FY26 web deck p17: 62; Q2FY26, Q3FY26, Q4FY26 and Q1FY27 decks: 62 | The sum holds. The dividend of 62 is a separate segment and matches the footnote. `source_ref` omits the sha. |
| Q2 FY26 | 59 | CDSL_01112025150330_InvestorPresentationFinal_Signed.pdf (bcb184cb4e989b5f) | 18 | Q2FY26: 115 / **59** / 62 / - / 54 = 290 | yes | Q3FY26, Q4FY26 and Q1FY27 decks: 59; Q2FY27 deck: 59 | The sum holds. The Q2FY27 deck splits Other Income 54 into Investment 17 + Other 37 (total still 290). Transaction charges are unchanged. |
| Q3 FY26 | 60 | CDSL_31012026152749_InvestorpresentationSD_02012026.pdf (9c4502a9b540d4be) | 18 | Q3FY26: 113 / **60** / 59 / 47 = 279 | yes | Q4FY26 and Q1FY27 decks: 60; Q2FY27 deck: 60 | The sum holds. The Q2FY27 deck splits Other Income 47 into 23 + 24. Transaction charges are unchanged. |
| Q4 FY26 | 59 | CDSL_02052026161257_NSEIntimation_InvestorPresentation.pdf, local copy CDSL_Q4FY26_InvestorPPT_web.pdf (e5171db3e83e28d2) | 18 | Q4FY26: 114 / **59** / 17 / 25 = 215 | yes | Q1FY27 deck: 59; Q2FY27 deck: 59 | The sum holds. |
| Q1 FY27 | 66 | CDSL_01082026134647_NSEIntimation_InvestorPresentation.pdf, downloaded (3923fe1b0b46c992) | 18 | Q1FY27: 128 / **66** / 27 / 40 / 66 = 327 | yes | Local Q1FY27 web deck: 66; Q2FY27 deck: 66 | The sum holds. The Q2FY27 deck splits Other 66 into Investment 36 + Other 30. The dividend of 40 is the ₹39.50 crore in the footnote. |
| Q2 FY27 | 68 | CDSL_31102026155542_CDSL_InvestorPresentation_Signed.pdf, local copy CDSL_Q2FY27_InvestorPPT_web.pdf (10e58ea8cb737b0e) | 18 | Q2FY27: 129 / **68** / 102 / 18 / 42 = 359 | yes | none (latest deck) | The sum holds. The 18 sits in the Investment Income segment, which is new in this deck. |

## Restatements and mismatches
- No deck restates transaction charges for any of the 8 quarters. Every later deck that shows a quarter gives the same value.
- The Q2 FY27 deck reclassifies Other Income into Investment Income + Other Income for Q2 FY26 to Q1 FY27. Bar totals and transaction charges are unchanged.
- The quarterly results filings in `data/raw/cdsl/*_ResultsWeb.pdf` show only "Revenue from operations" in aggregate, with no transaction-charges line, so they cannot cross-check this metric. [SOURCE NEEDED: no filing-level transaction-charges breakout; the investor deck is the only official source]

## Verdict
All 8 facts match their cited page and quarter column, and each cited sum equals the bar-top total income. All 8 are fit to mark reviewed. Optional tidy-up: add the sha prefix (16e6a383b0ba2804…) to the `source_ref` of the Q4 FY25 and Q1 FY26 facts.
