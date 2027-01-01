# FAIR implementation ecosystem for toxicology

[![CI](https://github.com/johannehouweling/FAIR-implementation-ecosystem-for-toxicology/actions/workflows/ci.yml/badge.svg)](https://github.com/johannehouweling/FAIR-implementation-ecosystem-for-toxicology/actions/workflows/ci.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24215047.svg)](https://doi.org/10.5281/zenodo.24215047)
[![Software Heritage](https://archive.softwareheritage.org/badge/origin/https://github.com/johannehouweling/FAIR-implementation-ecosystem-for-toxicology/)](https://archive.softwareheritage.org/browse/origin/?origin_url=https://github.com/johannehouweling/FAIR-implementation-ecosystem-for-toxicology)
[![Data: CC BY-SA 4.0](https://img.shields.io/badge/data-CC%20BY--SA%204.0-lightgrey)](LICENSE-DATA)
[![Code: MIT](https://img.shields.io/badge/code-MIT-lightgrey)](LICENSE)

The [ELIXIR Toxicology Community](https://elixir-europe.org/communities/toxicology) curates this inventory of standards, databases, collections, policies and tools that help make toxicological data findable, accessible, interoperable and reusable (FAIR). The dataset assembles resources from on community publications, expert contributions, the [FAIRsharing Toxicology collection](https://doi.org/10.25504/FAIRsharing.f60a10) and toxicology FAIR Implementation Profiles (FIPs). Each resource is annotated by FAIRsharing record type and FAIR-supporting resource (FSR) type according to the [FIP ontology](https://w3id.org/fair/fip/terms/).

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
- [`figures/`](figures/) – Figures 1 to 3 and Supplementary Figure 1 (SVG and PDF), their generation scripts and RO-Crate metadata.

## Curation workflow 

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
uv run --group figures python figures/fig1_ecosystem.py        # Figure 1, the timeline with the relations that involve toxicology, from the dashboard in build/site or at an address given
uv run --group figures python figures/fig2_fers.py             # Figure 2 and the counts of its legend, from the dataset
uv run --group figures python figures/fig2_fers.py b           # Figure 2b, the same with the resources only for regulatory assessment apart from toxicology
uv run --group figures python figures/fig3_subdomains.py       # Figure 3, the two drawings of the Subdomain comparison, from the same page as Figure 1
uv run --group figures python figures/figS1_relations.py       # Supplementary Figure 1, every relation, each origin on a circle, from the same page as Figure 1
```

`fairsharing`, `fip`, `sheet`, `site` and `export-fairsharing` take `--offline`; `fip --report` writes the
choices of the two FIPs per FIP question to `build/fip-convergence.md`. `validate --report` adds the warnings to a
markdown file, and `sheet --compare` lists where a workbook, such as the exported live sheet, differs from the one
built.

## Licences and attribution

- **Code** is released under the [MIT licence](LICENSE).
- **Dataset, documentation and dashboard** are released under [CC BY-SA 4.0](LICENSE-DATA) and include information from [FAIRsharing](https://fairsharing.org/), licensed under the same terms.
- **FIP declarations** are sourced from the [PARC Toxicology FIP](https://w3id.org/np/RAKa7vUwc8qVbktDqDSpuq7lRrrKcjPKvkB4Tn7WHvr7E) and [Reference AOP FIP](https://w3id.org/np/RAQMnw2u-ZG_zVkVIzEdtYn3o4tYqyhsnOhiWaMLG01Bc) nanopublications and are available under CC0 unless otherwise stated.

The dashboard uses [Cytoscape.js](https://js.cytoscape.org/) ([Franz et al., 2016](https://doi.org/10.1093/bioinformatics/btv557)) for network visualisation and timeline grouping, and the [CiSE layout](https://github.com/iVis-at-Bilkent/cytoscape.js-cise) ([Dogrusoz et al., 2013](https://doi.org/10.1109/TVCG.2012.178)) for circular layouts. These libraries and their dependencies are distributed unchanged under the MIT licence. See the [bundled licence notices](src/fairtox/cytoscape-cise-licences.txt).

## How to cite

When using this dataset, cite the **version-specific DOI** of the release used, available on [Zenodo](https://doi.org/10.5281/zenodo.24215047), and acknowledge [FAIRsharing](https://fairsharing.org/). Citation metadata are provided in [CITATION.cff](CITATION.cff).

For the accompanying analysis and figures, cite the ELIXIR Toxicology Community preprint [*10 years of FAIR implementation in toxicology*](https://doi.org/10.26434/chemrxiv.15013000/v1).

The DOI [10.5281/zenodo.24215047](https://doi.org/10.5281/zenodo.24215047) refers to all versions of the dataset.
