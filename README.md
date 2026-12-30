# Unsupervised Learning for Spatiotemporal Pattern Discovery in Brazilian Ethanol Road-Freight Prices and Implications for Sustainable Logistics

**Article:** Sustainability (MDPI), manuscript ID sustainability-4709183. Accepted for publication; DOI and final bibliographic details will be added after publication.

**Authors:** Giovanna Nanzeri Boldarini; Sarah Barbosa Tosi; Roberto Fray da Silva; Thiago Guilherme Péra; Roberto Arruda de Souza Lima.

## Accepted article — supplementary and reproducibility materials

| Material | Location |
|---|---|
| Computational analysis and reproducibility materials (File S1) | [accepted-version/File_S1_Analysis](accepted-version/File_S1_Analysis/) |
| Systematic review search and screening documentation (File S2) | [accepted-version/File_S2_Systematic_Review](accepted-version/File_S2_Systematic_Review/) |

These directories contain the same files as the two supplementary archives submitted with the final proof. File S1 contains public checks, authorized-input analysis code, an optional notebook, aggregate outputs, and software records. File S2 contains search queries, raw hit counts, recorded PRISMA flow, and the included studies cross-referenced to the article.

## Existing workflow notebooks

The original notebooks are preserved, not overwritten. They document the broader workflow; the accepted-version supplements describe the additional checks and the limitations of reproducibility without confidential data.

- [00 — Reproducibility and run order](00_Reproducibility_and_Run_Order.ipynb)
- [01 — Exploratory analysis and external variables](01_Exploratory_Analysis_External_Variables.ipynb)
- [02 — Monthly spatial clustering](02_Monthly_Spatial_Clustering_Analysis.ipynb)
- [03 — Quarterly spatial clustering](03_Quarterly_Spatial_Clustering_Analysis.ipynb)
- [04 — Semiannual spatial clustering](04_Semiannual_Spatial_Clustering_Analysis.ipynb)
- [05 — Annual spatial clustering](05_Annual_Spatial_Clustering_Analysis.ipynb)
- [06 — Cross-scenario model comparison](06_Cross_Scenario_Model_Comparison.ipynb)

For the original workflow, see the root requirements.txt and data/README.md. For the accepted-version analyses, use the environment and instructions inside File S1.

## Run public checks

```bash
cd accepted-version/File_S1_Analysis
python code/check_public.py
```

The aggregate-only checks require no private freight matrix. A full fit requires separately authorized access. No confidential route quotations, individual labels, or private files are released. See [REPRODUCIBILITY_NOTES.md](REPRODUCIBILITY_NOTES.md) for scope and [MANIFEST.md](MANIFEST.md) for checksums of the accepted-version update.

## Citation

See [CITATION.cff](CITATION.cff). Citation details will be updated after the publisher assigns the DOI and issue/article number.
