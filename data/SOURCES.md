# Evidence ledger

Checked December 2026. The material dataset is an educational benchmark, not a supplier-specific life-cycle inventory. Numeric ranges were transcribed from the published engineering reference below for selected materials; each CSV row identifies its source page. The enriched export derives midpoint and normalized scores in code. All weights, fixed anchors and recyclability ratings are explicitly project assumptions.

## Material reference

- Mike Ashby, *Material property data for engineering materials*, 5th edition, October 2021, Ansys Granta EduPack, Table A10 (printed pages 26–28). <https://www.ansys.com/content/dam/amp/2021/august/webpage-requests/education-resources-dam-upload-batch-2/material-property-data-for-eng-materials-BOKENGEN21.pdf>
  - Page 26: selected polymers (PET, polyethylene proxy for HDPE/LDPE, PP, PS, PVC, ABS, nylon, PC, PMMA, natural rubber).
  - Page 27: selected metals, wood, paper/cardboard and GFRP. Copper-alloy factors are only a rough proxy for pure copper wire. Paper/cardboard values are generic, not a corrugated-specific inventory.
  - Page 28: soda-lime and borosilicate glass, concrete, brick and stone.
  - Reference units: embodied energy (MJ/kg), carbon footprint (kg/kg as labelled in the reference), water demand (L/kg). The source does not provide project-specific system boundaries, supplier energy mixes or material grades for these products. Water demand is not scarcity-weighted impact.
  - Educational use only in this project; verify third-party licensing and obtain suitable commercial data before using it commercially.
- US Environmental Protection Agency, *How Do I Recycle Common Recyclables?* <https://www.epa.gov/recycle/how-do-i-recycle-common-recyclables>. Qualitative collection/recovery guidance only; not a source for measured recycling percentages or UAE/EU collection rates.
- US EPA, *Standardized Terms for Materials Accepted by Municipal Recycling Programs*. <https://www.epa.gov/circulareconomy/standardized-terms-materials-accepted-municipal-recycling-programs>. General collection categories; local availability and product construction vary.

## UAE

- UAE Government, *Waste management* (Federal Law No. 12 of 2018 and implementing rules): <https://u.ae/en/information-and-services/environment-and-energy/waste-management>.
- Dubai Municipality, *Dubai to enforce final phase of single-use plastic ban from 2026*, 24 Dec 2025: <https://www.dm.gov.ae/dubai-to-enforce-final-phase-of-single-use-plastic-ban-from-2026/>. Dubai resolution and its alignment with national restrictions. Verify the exact federal/local requirements for a given product.
- UAE Government, *The UAE's Net Zero 2050 Strategy*: <https://u.ae/en/about-the-uae/strategies-initiatives-and-awards/strategies-plans-and-visions/environment-and-energy/the-uae-net-zero-2050-strategy>. A national policy direction, not a product certification standard.

## European Union

- Regulation (EU) 2024/1781, Ecodesign for Sustainable Products Regulation: <https://eur-lex.europa.eu/eli/reg/2024/1781/oj>. Framework and product-specific measures.
- European Commission, *Packaging waste*, Regulation (EU) 2025/40: <https://environment.ec.europa.eu/topics/waste-and-recycling/packaging-waste_en>. General application date 12 August 2026; phased duties and exceptions.
- Directive (EU) 2019/904, reduction of the impact of certain plastic products on the environment: <https://eur-lex.europa.eu/eli/dir/2019/904/oj>.

## International

- ISO 14040:2006, life-cycle assessment principles and framework: <https://www.iso.org/standard/37456.html>.
- ISO 14021:2026, self-declared environmental claims: <https://www.iso.org/standard/14021>.
- ISO standards catalogue: <https://www.iso.org/standards.html>. Standards are not universal laws.

## AI and deployment

- Gemini API pricing and free-tier data use: <https://ai.google.dev/gemini-api/docs/pricing>.
- Gemini API documentation: <https://ai.google.dev/gemini-api/docs>.
- Streamlit Community Cloud: <https://docs.streamlit.io/deploy/streamlit-community-cloud>.

The regulation summaries are educational paraphrases of primary sources. They are not a legal determination; review product-specific law and local requirements before making claims. The offline recommendation text was authored for this project and is conditional, not engineering-validated. The AI uses only supplied data and does not perform live legal research.
