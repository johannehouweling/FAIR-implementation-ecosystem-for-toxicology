# FAIR implementation ecosystem for toxicology

[![CI](https://github.com/johannehouweling/FAIR-implementation-ecosystem-for-toxicology/actions/workflows/ci.yml/badge.svg)](https://github.com/johannehouweling/FAIR-implementation-ecosystem-for-toxicology/actions/workflows/ci.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24215047.svg)](https://doi.org/10.5281/zenodo.24215047)
[![Software Heritage](https://archive.softwareheritage.org/badge/origin/https://github.com/johannehouweling/FAIR-implementation-ecosystem-for-toxicology/)](https://archive.softwareheritage.org/browse/origin/?origin_url=https://github.com/johannehouweling/FAIR-implementation-ecosystem-for-toxicology)
[![Data: CC BY-SA 4.0](https://img.shields.io/badge/data-CC%20BY--SA%204.0-lightgrey)](LICENSE-DATA)
[![Code: MIT](https://img.shields.io/badge/code-MIT-lightgrey)](LICENSE)

A curated dataset of the resources used in toxicology to make data and metadata findable, accessible, interoperable
and reusable, with the code to curate it and to publish its dashboard. It underlies Figures 1 and 2 of the ELIXIR
Toxicology Community [preprint](https://doi.org/10.26434/chemrxiv.15013000/v1). The dataset draws on community
publications, expert contributions, the FAIRsharing Toxicology collection and toxicology FAIR Implementation
Profiles (FIPs). For each resource it records when it was first published, its FAIRsharing type,
its types in the FIP ontology, the data life cycle phases it supports, its sub-domains and its relations to other
resources.

Dashboard: https://johannehouweling.github.io/FAIR-implementation-ecosystem-toxicology-timeline/

The [About tab](https://johannehouweling.github.io/FAIR-implementation-ecosystem-toxicology-timeline/#about)
describes how the dataset is built and counts it before any filter: candidates by screening decision for each source
(the FAIRsharing Toxicology collection, each FIP, the community white paper, each published INTOXICOM workshop
report, the FAIRsharing community report and domain experts), resources by type and origin, toxicology resources
linked to generic and life-science infrastructure by phase and, for the
[life-science links](https://johannehouweling.github.io/FAIR-implementation-ecosystem-toxicology-timeline/#life-sciences), by relation type, toxicology
resources by the combination of phases they support (a Venn diagram that lists each region's resources) and by
sub-domain and phase. Each build derives these counts from the same records, relations and source snapshots;
reordering them leaves the counts unchanged. Only aggregate counts appear on the page, and the downloads omit
individual confirmation status. Its [glossary](https://johannehouweling.github.io/FAIR-implementation-ecosystem-toxicology-timeline/#subdomain-glossary)
takes the sub-domains, phases, origins, relation labels and FAIRsharing registries it uses from the data
dictionary and links each to its entry there.

## Contents

- `data/fair-tox-ecosystem.jsonld`: the dataset (JSON-LD with schema.org, DCAT and the FIP ontology; FAIRsharing DOIs
  as identifiers).
- `data/changes.csv`: every change to a curated field or relation since the first version, with its own UUID, its
  date, process or curator, and source; it is published with the code.
- `docs/inclusion-criteria.md`: the rules (how resources are selected, classified, related and curated).
- `docs/data-dictionary.md`: the format (fields with their terms, and the controlled vocabularies).
- `queries/`: the SPARQL queries behind the counts of relations, hubs and resources without relations, run with
  `fairtox query` over the resources in the figure.
- `CHANGELOG.md`: what changed in each version; versions are tagged (`v0.2.0`).
- `src/fairtox/`: the `fairtox` command line tool, with the dashboard's page, its editor for this computer
  (`edit.py`, `editor.js`) and the Cytoscape.js
  (`cytoscape.min.js`, version 3.35.0, unchanged) that draws its Relations view, with the CiSE layout of its circle
  views (`cytoscape-cise.js` 2.0.1 and the `layout-base.js` 2.0.1, `avsdf-base.js` 1.0.0 and `cose-base.js` 2.2.0 it
  needs, unchanged, their licences in `cytoscape-cise-licences.txt`), and groups related resources in the rows of its
  timeline. The browser tests in `tests/` open
  the dashboard in Google Chrome and are skipped without the figures group (`uv sync --all-groups`).
- `figures/`: Figures 1 and 2 of the paper, as SVG and PDF, with the two scripts that make them from the built
  dashboard and the dataset; `ro-crate-metadata.json` describes the folder as an RO-Crate. The scripts need Arial, and
  Figure 1 Google Chrome.

## Data flow

The dataset stores only what is curated; FAIRsharing record data and the FIP declarations are read when the outputs are
built ([data dictionary](docs/data-dictionary.md#fields-added-at-build-time)). FAIRsharing is read with the login in
`.env` (see `.env.example`). A pull request's build, which publishes nothing, uses the last cache of any day (`FAIRSHARING_CACHE_ANY_DAY`). The FIPs are read from their nanopublications, and the FIP ontology from its IRI
(`https://w3id.org/fair/fip/terms/`), once, into `build/fip`; the names of creators given as ORCID or ROR links from those registries' public APIs, into
`build/pids`. `--offline` reads the local caches in `build/fairsharing`, `build/fip` and `build/pids`, left by an earlier
run, instead.

CI lints the code (ruff, its pyflakes rules), tests every change, runs `fairtox validate --strict`, checks the published dataset against CODATA's CDIF
Discovery profile 1.1 (its SHACL rules, with pyshacl), checks that the links in the dataset and the
documentation resolve (lychee; a link that fails is listed in the run's summary and does not stop the build; a link
that resolved in the last seven days is not requested again;
FAIRsharing, the Wayback Machine,
the dataset's own w3id.org identifiers and a few sites that answer no automated client are left out), redraws the
figures and, on `main`, commits the figures that changed. Then release-please
keeps a release pull request open with the next version and its `CHANGELOG.md` entry, made from the Conventional
Commits (`feat`, `fix`, `docs`) since the last release. A change to the data is committed as `feat(data)` and raises
the middle number of the version; any other change is a `fix` or `docs` and raises the last. Merging the release
pull request releases that version: release-please tags it and publishes a GitHub release, and the build publishes
the dashboard, once for each version, so the dashboard always shows a released version.
Dependabot proposes the updates of the actions and of the Python packages once a month, one pull request for each;
its runs get no secrets, so they lint, test and validate but build no dashboard.
Zenodo archives every release of the dashboard repository, as a dataset, through its GitHub link, and reads its
`.zenodo.json`, which the build writes: the authors with ORCID iD and affiliation, the licence, the grants, the
version and a link to this repository. The dashboard repository gets its release, with the same tag, from a workflow
of its own, which the build keeps in place (`.github/dashboard-release.yml`). The dashboard asks Zenodo for the DOI
of the version it shows when it opens, and links the DOI of all versions until Zenodo has archived that version.
It counts its visits with [GoatCounter](https://www.goatcounter.com), which collects no personal data; a copy opened
on this computer is not counted.
Co-authors curate in a Google Sheet made with `fairtox sheet`; `fairtox ingest` reads it back row by row, as the
[criteria](docs/inclusion-criteria.md#7-process) describe. A curator can also draw a relation between two dots of the
Relations view in `fairtox edit`, the dashboard on their own computer, which saves it in the dataset and the change log;
its line goes into the Sheet the same day. A freshly built sheet, once uploaded, needs "Allow multiple
selections" switched on for Sub-domains, FSR type and Phase by hand, because an .xlsx cannot carry it. A workflow
reads the sheet back once a week, then FAIRsharing, checking each new row against it, and the FIPs, and keeps
one pull request open with what changed, and each run's report in the open issue "Data refresh report"; the report
also lists the warnings that would stop main and where the live sheet differs from a fresh build; the run keeps the
exported sheet for 90 days.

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
