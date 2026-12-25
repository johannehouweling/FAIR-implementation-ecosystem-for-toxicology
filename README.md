# FAIR implementation ecosystem for toxicology

[![CI](https://github.com/johannehouweling/FAIR-implementation-ecosystem-for-toxicology/actions/workflows/ci.yml/badge.svg)](https://github.com/johannehouweling/FAIR-implementation-ecosystem-for-toxicology/actions/workflows/ci.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24215047.svg)](https://doi.org/10.5281/zenodo.24215047)
[![Software Heritage](https://archive.softwareheritage.org/badge/origin/https://github.com/johannehouweling/FAIR-implementation-ecosystem-for-toxicology/)](https://archive.softwareheritage.org/browse/origin/?origin_url=https://github.com/johannehouweling/FAIR-implementation-ecosystem-for-toxicology)
[![Data: CC BY-SA 4.0](https://img.shields.io/badge/data-CC%20BY--SA%204.0-lightgrey)](LICENSE-DATA)
[![Code: MIT](https://img.shields.io/badge/code-MIT-lightgrey)](LICENSE)

The ELIXIR Toxicology Community curates this inventory of standards, databases, collections, policies and tools that help make toxicological data findable, accessible, interoperable and reusable (FAIR). The dataset assembles resources from on community publications, expert contributions, the [FAIRsharing Toxicology collection](https://doi.org/10.25504/FAIRsharing.f60a10) and toxicology FAIR Implementation Profiles (FIPs). Each resource is annotated by FAIRsharing record type and FAIR-supporting resource (FSR) type according to the [FIP ontology](https://w3id.org/fair/fip/terms/).

This repository contains the data and code for [Figure 1](figures/fig1_ecosystem.pdf) and [Figure 2](figures/fig2_fers.pdf) of the preprint [*10 years of FAIR implementation in toxicology*](https://doi.org/10.26434/chemrxiv.15013000/v1).

Dashboard: https://johannehouweling.github.io/FAIR-implementation-ecosystem-toxicology-timeline/

## Contents

- [`data/fair-tox-ecosystem.jsonld`](data/fair-tox-ecosystem.jsonld) – Curated dataset in JSON-LD using Schema.org, DCAT and the FIP ontology, with FAIRsharing DOIs as identifiers.
- [`data/changes.csv`](data/changes.csv) – Field and relationship changes, each with a UUID, date, curator or process, and source.
- [`docs/inclusion-criteria.md`](docs/inclusion-criteria.md) – Resource selection, classification, relationships and curation workflow.
- [`docs/data-dictionary.md`](docs/data-dictionary.md) – Field definitions, semantic mappings and controlled vocabularies.
- [`queries/`](queries/) – SPARQL queries for relationship counts, network hubs and resources without recorded relationships.
- [`CHANGELOG.md`](CHANGELOG.md) – Changes by release.
- [`src/fairtox/`](src/fairtox/) – The `fairtox` command-line tool, interactive dashboard and local editor, including Cytoscape.js and the CiSE layout for network visualisation.
- [`figures/`](figures/) – Figures 1 and 2 (SVG and PDF), their generation scripts and RO-Crate metadata.

## Data flow

The dataset stores only curated resources. FAIRsharing metadata and FIP declarations are retrieved at build time (see the [data dictionary](docs/data-dictionary.md#fields-added-at-build-time)). FAIRsharing credentials are read from `.env` (see `.env.example`). Pull request builds reuse the latest available cache (`FAIRSHARING_CACHE_ANY_DAY`) and publish nothing. FIP declarations and the [FIP ontology](https://w3id.org/fair/fip/terms/) are cached in `build/fip`, and creator names retrieved from ORCID and ROR in `build/pids`. Use `--offline` to reuse caches from a previous build.

CI lints and tests the code, runs `fairtox validate --strict`, validates the published dataset against CODATA's CDIF Discovery profile 1.1 using SHACL, checks links and regenerates the figures. Broken links are reported without failing the build. Updated figures are committed automatically on `main`.

Release-please maintains a release pull request with the next version and `CHANGELOG.md` entry based on Conventional Commits. Data changes (`feat(data)`) trigger a minor release, while `fix` and `docs` trigger a patch release. Merging the pull request creates a tagged GitHub release and publishes the dashboard.

Dependabot proposes monthly updates to GitHub Actions and Python dependencies. Its workflows run linting, tests and validation without building the dashboard.

Zenodo archives each dashboard release as a dataset under the same version tag as the source code. Citation metadata are generated in `.zenodo.json`. The dashboard displays the version-specific DOI once available, otherwise linking to the DOI covering all versions. [GoatCounter](https://www.goatcounter.com) tracks visits to the published dashboard without collecting personal data.

Co-authors curate resources through a shared Google Sheet (`fairtox sheet`, `fairtox ingest`) or the local dashboard editor (`fairtox edit`), following the [curation workflow](docs/inclusion-criteria.md#7-process). Newly uploaded sheets require multiple selections to be enabled manually for Sub-domains, FSR type and Phase.

A weekly workflow imports sheet edits, checks FAIRsharing and FIP declarations, and opens or updates a pull request for review. Warnings and discrepancies are recorded in the *Data refresh report* issue. Exported sheets are retained for 90 days.

## Commands

Requires [uv](https://docs.astral.sh/uv/). Run from the repository root.

```bash
uv sync
uv run fairtox validate                                        # check; --strict, used by CI, also fails on warnings
uv run --env-file .env fairtox fairsharing                     # new collection members, unchecked rows searched; --apply stores them
uv run fairtox fip                                             # FIP match report; --apply stores links and new rows
uv run --env-file .env fairtox sheet build/curation.xlsx       # curation workbook, edited as a Google Sheet
uv run fairtox ingest build/curation-sheet.xlsx                # read the sheet back row by row; --report adds a summary
uv run --env-file .env fairtox site build/site                 # dashboard, published dataset, CSV files and vocabulary
uv run fairtox edit --by JH                                    # the dashboard on this computer: draw a relation between two dots
uv run --env-file .env fairtox export-fairsharing build/       # what FAIRsharing would accept; nothing is posted
uv run fairtox query queries/hubs.rq                           # a SPARQL query over the resources in the figure; CSV
uv run --group figures python figures/fig1_ecosystem.py        # Figure 1, from the dashboard in build/site or at an address given
uv run --group figures python figures/fig2_fers.py             # Figure 2 and the counts of its legend, from the dataset
```

`fairsharing`, `fip`, `sheet`, `site` and `export-fairsharing` take `--offline`; `fip --report` writes the
choices of the two FIPs per FIP question to `build/fip-convergence.md`. `validate --report` adds the warnings to a
markdown file, and `sheet --compare` lists where a workbook, such as the exported live sheet, differs from the one
built.

## Licences

The code is licensed MIT ([LICENSE](LICENSE)). The dataset, documentation and dashboard are licensed CC BY-SA 4.0
([LICENSE-DATA](LICENSE-DATA)) because they contain information from [FAIRsharing](https://fairsharing.org), licensed
CC BY-SA 4.0. The FIP declarations come from the nanopublications of the
[PARC Toxicology FIP](https://w3id.org/np/RAKa7vUwc8qVbktDqDSpuq7lRrrKcjPKvkB4Tn7WHvr7E) and the
[Reference AOP FIP](https://w3id.org/np/RAQMnw2u-ZG_zVkVIzEdtYn3o4tYqyhsnOhiWaMLG01Bc), licensed CC0, or as stated in
each. The dashboard's Relations view is drawn, and its timeline's rows grouped, by [Cytoscape.js](https://js.cytoscape.org), licensed MIT and shipped
unchanged as `src/fairtox/cytoscape.min.js` (Franz et al. 2016, Bioinformatics 32:309–311,
doi:10.1093/bioinformatics/btv557). Its circle views use the CiSE layout (Dogrusoz et al. 2013, IEEE Transactions on
Visualization and Computer Graphics 19:953–966, doi:10.1109/TVCG.2012.178) through
[cytoscape-cise](https://github.com/iVis-at-Bilkent/cytoscape.js-cise) and the files it needs, licensed MIT and shipped
unchanged with their licences in `src/fairtox/cytoscape-cise-licences.txt`.

## How to cite

Cite the dataset with the metadata in [CITATION.cff](CITATION.cff) and credit FAIRsharing. Zenodo archives its
versions: https://doi.org/10.5281/zenodo.24215047 stands for all of them, and each version has a DOI of its own.
The dataset is described in the preprint *10 years of FAIR implementation in Toxicology* (ChemRxiv, 2026,
https://doi.org/10.26434/chemrxiv.15013000/v1).
Built by the ELIXIR Toxicology Community.
