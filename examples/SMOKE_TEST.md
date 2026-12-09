# Post-deployment smoke test

The engine was exercised locally, but the Streamlit runtime and live Gemini API were not available in the build environment. Complete these checks on the deployed app before the demonstration. Record the observed results, not assumed successes.

| Check | Expected behaviour | Status at packaging |
|---|---|---|
| Open the public URL | GreenSpec overview loads with custom theme | Pending |
| Navigate to New assessment | Form shows materials, process, market and category | Pending |
| Submit blank product name | Clear validation message, no API request | Pending |
| Load PET water bottle example | Form populates expected input values | Pending |
| Analyse PET with AI disabled | Score 58.2/100; 4 indicators, 2 curated design directions | Pending live UI; engine passed |
| Chart controls | Radar and bar views display same four scores | Pending |
| Review regulation tab | UAE and international reference list; links open | Pending |
| Download PDF | Valid report matches visible result | Pending live UI; engine passed |
| Configure a free Gemini key and enable AI | Mode reads Gemini AI if provider responds successfully | Pending live API; mocked tests passed |
| Test invalid/absent key | Clearly labeled curated fallback; no app crash | Pending live UI; mocked tests passed |
| Open Materials lab | 25 rows, search and family filters work | Pending |
| Compare materials | Charts update for up to three selected materials | Pending |
| Download materials CSV | Includes numeric factors, scores and source links | Pending live UI; engine passed |
| Open Methodology | Weights, anchors, ratings and limitations visible | Pending |
| Check mobile / narrow browser | Controls are usable and text doesn't overflow | Pending |

For the ten real-world product cases, load each example from the assessment page. Record the actual AI/fallback mode and any engineering or regulatory issues. `assessment-test-results.csv` already contains observed offline engine outputs. Do not report browser/AI testing or engineering approval until those checks have actually been completed.
