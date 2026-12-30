# Reproducibility notes — accepted article

The two accepted-version directories contain the exact extracted contents of the journal supplements. See each directory's README or search protocol for detailed instructions.

## Computing environments

The original seven notebooks and root requirements.txt are retained. File S1 has separate requirements for the local reference and controlled version-comparison environments. Recorded versions and documentation URLs are in versions/software_inventory.csv. Missing historical version records are not substituted with present-day package versions.

## What can be checked publicly

Run from the File S1 root:

```bash
python code/check_public.py
```

The script verifies consistency and arithmetic of the aggregate outputs without refitting. With the File S1 requirements installed, its analysis script can recompute cross-scenario summaries from the included archive and its figure script can redraw Figure 5. Read the File S1 README before executing anything requiring private data. The regional C2 and C3 models, integrated-variable comparisons and the spatial maps are not refit by this supplement; their broader workflow is documented in the existing notebooks. No historical density-specific membership or new spatial-weights robustness result is claimed.

## Data protection

The private freight matrix is not provided and must not be placed in the repository. Freight quotations and identifiable route-level outputs may be used only in an authorized environment. Do not commit executed notebooks containing private inputs, paths, logs or outputs. Public files do not confer access rights to third-party databases. The supplementary literature log provides recorded aggregate screening information and exact search strings, not third-party bibliographic exports.

## Version control

The accepted-version packages are independent of the earlier workflow notebooks. The new manifest hashes updated files only; no verification of the checksums of unchanged legacy repository files is implied. After publication, add the final DOI and citation metadata.
