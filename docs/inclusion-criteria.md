# Inclusion and exclusion criteria

This document explains which resources the dataset contains and how that was decided. The rules are applied per
row in the dataset: every screened candidate keeps its row, with its decision and, when excluded, the reason.

## 1. Terminology

The terms follow the typology of FAIR Supporting Resources of Magagna et al. 2024 (*Ontological Analysis of FAIR
Supporting Resources*, CEUR-WS Vol-3882) and the FIP ontology, whose FSR typology gives the FSR types (data
dictionary, FSR type, with the ontology version they were checked against); validation warns when the ontology moves
on.

- A **FAIR Supporting Resource (FSR)** is any resource that supports FAIR implementation.
- A **FAIR-Enabling Resource (FER)** is an FSR that is essential to the operationalisation of the FAIR principles: a
  service, a specification or a data policy, such as an identifier service, a registry, a metadata schema or a
  structured vocabulary.

The dataset lists standards, databases, policies and guidance, collections, and tools or services that make data or
metadata findable, accessible, interoperable or reusable, each typed as an FER or another FSR (section 6).

## 2. Sources screened

| Source | Version | What it contributes |
|---|---|---|
| Manuscript draft | ELIXIR Toxicology Community paper, Google Docs export (8) of 2 Oct 2026, frozen by SHA-256 checksum in the dataset header | Every named entity in the text, Table 1, figure captions, to-do notes and comments |
| FAIRsharing Toxicology collection | Record 3496; membership as read on the retrieval date published with the dataset | All collection members |
| FAIRsharing neighbours | Records linked to collection members ("two hops") | Reported only; not screened |
| PARC Toxicology FIP | Nanopublication `https://w3id.org/np/RAKa7vUwc8qVbktDqDSpuq7lRrrKcjPKvkB4Tn7WHvr7E` (7 Sep 2026), read through its declaration index on the retrieval date published with the dataset | Every resource it declares, and the community that declares it |
| Reference AOP FIP | Nanopublication `https://w3id.org/np/RAQMnw2u-ZG_zVkVIzEdtYn3o4tYqyhsnOhiWaMLG01Bc` (14 Jul 2025), read the same way | Every resource it declares, and the community that declares it |
| Co-author additions | Rows added in the curation Sheet | New candidates |
| Co-author repository inventory | A co-author's list of repositories for toxicology data (a Google Sheet, read 21 Oct 2026; its name and the keys taken from it in the dataset header) | New candidates, added as rows |
| ELIXIR Toxicology Community documents | The documents listed in the data dictionary (Community documents) | Mentions of a row, ticked by curators in the sheet |

The PARC TOXRIC FIP (2024), an earlier FIP of the PARC toxicology community, is known but not imported.

The list of data repositories compiled for the impact section of the paper (repository list, version 2) was
considered and not used: it lists places to deposit or explore data for measuring reuse, not the resources the paper
discusses. The previous inventory of this work (FAIR_tox, audit of 2 Oct 2026) was not used for selection; its
first-release years, DOIs, FAIRsharing records and relations were used as evidence to be verified.

## 3. Inclusion criteria

A candidate is included when all of these hold:

- **I1** It is a resource, including a publication, guideline or standard, not an organisation, project, community or
  event, except a FAIR Implementation Community (section 5).
- **I2** It is named and identifiable: it has a homepage or a DOI. When the URL no longer resolves, a Wayback Machine
  URL is valid.
- **I3** It is or was publicly available. Discontinued resources are kept and marked as discontinued.
- **I4** Its use in toxicology is documented: it is named in the manuscript in a toxicology context, it is a member
  of the FAIRsharing Toxicology collection, it is declared in a toxicology FIP, it is mentioned in an ELIXIR
  Toxicology Community document, or a co-author added it or listed it in a repository inventory (section 2).
- **I5** It supports making data or metadata findable, accessible, interoperable or reusable.

## 4. Exclusion reasons

Each excluded row carries exactly one code.

| Code | Reason | Examples from the manuscript |
|---|---|---|
| E1 | Organisation, project, initiative, consortium, community or event, not a resource. Each of its named resources or research outputs gets its own row. For a FAIR Implementation Community (FIC), see section 5. | EU-ToxRisk, eNanoMapper (the project), NanoCommons (the project), OpenRiskNet, eTRANSAFE, FAIRplus |
| E2 | Principle, framework, concept, opinion, strategy, plan or roadmap that does not have the potential to provide a basis for the development of FAIR supporting resources. | The AOP framework, IATA |
| E3 | Unnamed or not identifiable (no homepage or DOI), and not found in the Wayback Machine. | Services or pipelines mentioned in passing without a name |
| E4 | Never publicly available. | A resource that cannot be found online and has no archived release |
| E5 | Duplicate, version or component of another row (see Covered by). | An alternative name or a version without its own identity |
| E6 | Outside chemical toxicology, which here does not include adverse events, preclinical safety testing of pharmaceuticals, pesticides and veterinary medicines, or drug safety related to product manufacturing and R&D. | Toxinology or clinical adverse-event grading resources |

## 5. Rules for borderline cases

- **Project and product.** The project is excluded (E1); each named product is judged on its own (for example the
  eNanoMapper ontology and database, the NanoCommons Knowledge Base, AOPLink from OpenRiskNet).
- **FAIR Implementation Communities.** A community is kept only when a valid (not invalidated) FIC nanopublication
  identifies it. The row is typed FAIR Implementation Community, takes that nanopublication as its identifier, and is
  listed but not drawn in the figure. `fairtox fip` lists the FIC nanopublications whose name or homepage matches an
  E1 row, and `--apply` adds the communities that declare a FIP; curators check only that a nanopublication is the
  same community and never judge whether a community is a FIC. Every other community stays E1.
- **Availability.** A resource the manuscript names but that cannot be found (for example the eTRANSAFE knowledge
  hub, ToxDataExplorer) stays undecided until the co-authors confirm it exists or existed (I3).
- **Guidance, test guidelines and quality systems.** Guidance on how to report, share or describe data is included as
  a policy, and so is a guideline that standardises how an experiment is run (I1).
- **Domain-agnostic resource and toxicology instance.** Both are rows when each has its own identity, such as RDMkit and its
  toxicology page, or FAIRsharing and the Toxicology collection. The toxicology instance has origin Toxicology and a
  relation to the domain-agnostic resource it builds on.
- **Versions and successors.** A successor is its own row when it has its own name, identifier or paper (for example
  ISA-JSON after ISA-Tab); otherwise it is covered by the original (E5).
- **Licences.** A single data usage licence is not a row of its own: the SPDX License List, which lists it, covers
  it (E5).
- **RDF conversions.** A conversion is its own row only with its own identifier, endpoint or paper (AOP-Wiki RDF,
  AOP-DB RDF).
- **Programmes and their data.** A screening programme counts only through a named data resource (for example the
  ToxCast and Tox21 data rather than the programmes).
- **Domain-agnostic web and semantic-web standards** (RDF, OWL, SPARQL, JSON-LD, nanopublications) and FAIR assessment tools
  (F-UJI) are resources with origin Domain-agnostic when the manuscript uses them for toxicology.

## 6. Classification

- **Origin** says where a resource comes from, what it was made for (data dictionary, Origin).
- **FSR types.** Each resource gets every type of the FSR typology of the FIP ontology that applies. When a
  toxicology FIP declares the resource, its types are those of the typology that the FIP's own description gives it.
  Otherwise the kind of resource decides: a database, including a portal or a report
  repository, is a Domain-specific or Generalist registry, as databases are in FIPs; an identifier scheme is an
  Identifier service; a terminology or ontology a Structured vocabulary or Semantic model; a reporting guideline, model
  or format a Metadata schema or Knowledge representation language; a licence a Data usage license; guidance,
  including regulatory guidance, training material and statements on the FAIR principles, a FAIR practice; a tool or
  service, including software, its service type, such as Editor, FAIR Analysis Service or Validation service. A FAIR
  Implementation Community has no other type. The class (FAIR-Enabling Resource or other FAIR Supporting Resource)
  follows from the types: a resource is a FAIR-Enabling Resource when one of its types is. So do the FAIR principles: a
  resource has the principles its FSR types enable in the FIP ontology, and none when they enable none. The FIP
  declarations name the FIPs that declare a resource; they assign no principle.
- **Phase.** A toxicology resource's phase is the data life-cycle phase it acts on, whoever made it (data dictionary,
  Phase). When it acts on several, its phase is the earliest at which it must be applied, and every phase it acts on
  is recorded as its span.
- **Creator types.** Who created a toxicology resource is recorded separately as one or more creator types (data
  dictionary, Creator types). A resource made by a consortium gets all types that apply; the organisations are named
  in Creator.
- **Building on FAIR** is derived, not chosen: a toxicology resource builds on FAIR when it was first published in
  2016 or later and implements, extends or profiles a domain-agnostic resource, such as a toxicology FAIR Implementation Profile building on the FIP.
- **Lanes.** The dashboard places Domain-agnostic resources in Domain-agnostic infrastructure, Life Sciences resources in Life sciences
  infrastructure, and toxicology resources in the lane of their phase (data dictionary, Lanes). Data generation and
  Data integration together form the toxicology infrastructure; Regulatory assessment stands apart. The figure draws
  Data integration above Data generation; the phases keep their life-cycle order. The toxicology
  lanes can also be arranged by creator type, with one lane for resources made jointly. FAIR Implementation
  Communities are listed but not drawn.
- **Subdomains** are those of the manuscript (data dictionary, Subdomains). Members of the ELIXIR Toxicology
  Community defined them before resources were collected, and co-authors working in each subdomain collected and
  reviewed its resources. They are proposed from the section that discusses a resource and from its FAIRsharing
  subjects, and a resource may have several. Conventional toxicology covers in vivo and in vitro studies.
- **Scope of the manuscript.** The manuscript reviews the FAIR resources of experimental and computational toxicology
  that serve the assessment of chemical risks to human health (Introduction); the dedicated FAIR infrastructures of
  epidemiology, pharmacovigilance, ecotoxicology and the exposome are outside its scope. Each subdomain is in scope
  or outside scope: exposome and eco-toxicology are outside scope because no co-author represents them; the others
  are in scope. A resource whose subdomains are all outside scope remains included, in the dataset and in the
  dashboard's list, but is left out of the figure and the analysis of relations; the dashboard draws it only when a
  visitor chooses one of its subdomains. The dataset itself keeps the wider scope of the ELIXIR Toxicology
  Community, so that a subdomain can be brought into scope when its resources are reviewed.
- **FAIRsharing type** is the FAIRsharing registry and record type, or Tool (data dictionary, FAIRsharing type).
- **First published** is the earliest date the resource was publicly available or formally described, recorded with
  its basis (data dictionary, Date basis) and its source. Sources are, in order: the DOI metadata of the describing
  paper, the first software release, the first ontology release, the publisher's or agency's page, the earliest web
  archive capture (as a lower bound only), and, as a last resort, FAIRsharing's year of creation.
- **Relations** use FAIRsharing's labels only, as FAIRsharing documents them (data dictionary, Relations, which also
  lists the registry pairs FAIRsharing allows for each label). A relation that FAIRsharing holds between two included
  resources under a child label, and that the dataset does not relate yet, is recorded under its parent label with
  evidence FAIRsharing, its note giving FAIRsharing's label: accepts and outputs as implements, shares_code_with and
  shares_data_with as related_to. A relation found elsewhere that FAIRsharing would give a child label is recorded
  under the parent label too, its note naming the child label. Where FAIRsharing relates two included resources that
  the dataset relates under another label, FAIRsharing's label replaces the dataset's. A
  relation must be possible: FAIRsharing allows its label between the FAIRsharing registries
  of its two resources; a Tool, which FAIRsharing does not register, or a Collection also counts as the registry of
  each of its FSR typology columns (FAIR Data Policy as a Policy, FAIR specification as a Standard, FAIR Supporting
  Technology as a Database); and implements is also possible from a FAIR-Enabling Resource to a FAIR specification,
  the domain and range of `fip:implements`. Any relation is possible while an end has no
  FAIRsharing type or is a Tool without an FSR type. A relation that is not possible is a warning (section 7); one
  that is possible but that FAIRsharing cannot hold is kept and flagged as not enterable in FAIRsharing. A lineage
  relation to a resource first published in a later year is a warning unless FAIRsharing asserts it. Each relation
  records its evidence (data dictionary, Relation evidence). FIP declarations are not relations.

## 7. Process

1. **Extraction.** Two independent passes listed every named entity in the manuscript draft, including entities that
   were then excluded, so that the counts are complete. The passes were reconciled, every row's line references,
   manuscript status and classification were checked against the text, and a final sweep looked for missed names.
2. **FAIRsharing and FIPs.** The collection members were added as undecided rows; `fairtox fairsharing --apply` adds
   new members the same way, their curated fields filled from their records. A member is matched to a manuscript row
   only through a recorded FAIRsharing record; homepage and name matches are proposed for a curator to confirm.
   Every row that is not excluded and has neither a FAIRsharing record nor a match is checked against FAIRsharing:
   `fairtox fairsharing` searches FAIRsharing for its name and other names, also for the parts in and around their
   brackets, each without common words such as "of" and up to its first ten words, and for the domain of its
   homepage; `--apply` proposes the record found with the same homepage, name or abbreviation, or a similar name, that
   no other row has, for a curator to confirm, or else records no record. The data refresh runs it after reading the
   sheet back, so a new row is checked in the same run; a search FAIRsharing does not answer leaves the row unchecked
   until the next run.
   `fairtox fip` reads both FIPs through their declaration indexes, skips invalidated declarations and reports how each
   declared resource matches a row (by FAIRsharing record, homepage or name); after review, `fairtox fip --apply` links
   the matched rows and adds the other declared resources as undecided rows. FAIRsharing record data and the FIP
   declarations are never stored: they are read when the outputs are built (data dictionary, Fields added at build
   time).
3. **Evidence.** Dates, homepages, descriptions and FAIRsharing records were researched for every included or
   undecided row, each with its source, and checked by a second pass. This research, the screening and classification
   proposals and the relation checks were drafted with an AI-assisted workflow (Claude Opus 5.5, Anthropic) and remain
   proposals until a curator confirms them (step 4). `data/changes.csv` records each change with its process and
   source (data dictionary, Change log).
4. **Curation.** Co-authors review every row in the curation Sheet. Disagreements are discussed and settled by the
   corresponding authors; the outcome and the reviewer's initials are recorded in the row and in `data/changes.csv`.
   Curators also tick, for each row, the ELIXIR Toxicology Community documents that mention it. A curator confirms a
   row by putting their initials in Reviewed by once every value up to Note is checked, and a relation likewise on the
   Relations tab; its values are then curator decisions. The folded context is not covered. A process that later
   changes a confirmed value empties Reviewed by, so the row is confirmed again. The data refresh reads the Sheet back
   with `fairtox ingest` once a week, row by row, and keeps the changes in one pull request for review. A row or
   relation with a problem, or one that would add an error or a warning, waits in the Sheet (a row with its relations)
   and is listed in the pull request until it is fixed; two lines with the same key both wait, and so do two lines with
   the same relation unless exactly one of them is signed: that line decides, and the unsigned copies are ignored and
   listed in the pull request. So does a row or relation that changed in the dataset after the Sheet was made, other
   than by an earlier read-back, until the Sheet is updated. A relation line whose resource, relation or target is
   edited replaces its relation; a relation whose line is deleted is left unchanged and listed in the pull request, and
   Keep set to remove drops it. A curator can also add a relation by drawing it between two dots of the Network view on
   their own computer (`fairtox edit`, with their initials): it takes only a label that adds no error or warning, is
   signed with those initials, with evidence curator, and is logged with source network editor; its line is written
   to the Sheet the same day.
5. **Release.** A version is released by merging the release pull request (README, Data flow); CI makes the release
   only after the tests pass and `fairtox validate --strict` finds no error or warning. The dashboard changes only
   with a release, once for each version, and Zenodo archives that version, so the dashboard shows a version Zenodo
   holds. The middle number of a version rises when the data changed, the last number for any other change.

## 8. Decision record

| Date | Decision | By |
|---|---|---|
| 2 Oct 2026 | A resource's lane follows where it comes from; guidance made by regulators belongs to Application. | Jente Houweling |
| 3 Oct 2026 | Relations use FAIRsharing's relation labels only, so that every relation can be entered in FAIRsharing. | Jente Houweling |
| 5 Oct 2026 | FERs only, not initiatives. The phase of a toxicology resource follows the stakeholder who created it. Subdomains are those of the manuscript; a resource can have several. Toxicology building on FAIR is a scope of its own. | Jente Houweling |
| 5 Oct 2026 | Alignment with the PARC Toxicology and Reference AOP FAIR Implementation Profiles follows after the first curated version. | Jente Houweling |
| 5 Oct 2026 | The phase of a toxicology resource is its main intended use, chosen directly; who made it is recorded separately as one or more creator types (wet-lab research, in silico research, regulator), so both can be plotted. "Toxicology building on FAIR" is no longer a scope: it is derived from a builds-on relation to a FAIR resource, and those resources sit in the toxicology lanes. This replaces the earlier rule that the creator sets the phase. | Jente Houweling |
| 5 Oct 2026 | Scope and lane FAIR are renamed Generic (generic infrastructure): several of these resources (RDF, OWL, SPARQL, nanopublications, FAIRsharing as BioSharing) predate the FAIR principles, so calling them FAIR was anachronistic. For the same reason a toxicology resource counts as building on FAIR only when first published in 2016 or later. | Jente Houweling |
| 8 Oct 2026 | The declarations of the PARC Toxicology FIP and the Reference AOP FIP are imported through each FIP's declaration index, never by community, which also returns earlier and invalidated profiles. Only these two FIPs are imported. A declaration in a toxicology FIP counts as documented toxicology use (I4). | Jente Houweling |
| 8 Oct 2026 | Resources are typed in the FIP ontology after Magagna et al. 2024: the type a FIP gives a resource comes first; otherwise the role that makes it FAIR-relevant decides, and content is a digital object. At most two types, under one direct FSR subclass. Principles come only from the FIP questions a resource is declared for. | Jente Houweling |
| 8 Oct 2026 | The phases become Data generation, Data integration and Regulatory assessment, defined by the data life cycle. A toxicology resource takes the earliest phase it acts on, and every phase it acts on is recorded as its span; the lanes follow. This replaces the phase by main intended use. | Jente Houweling |
| 8 Oct 2026 | FAIR Implementation Communities are recognised mechanically: a community is kept, typed FAIR Implementation Community, only when a valid FIC nanopublication identifies it, and is listed but not drawn. Curators check only that a nanopublication is the same community, never whether a community is a FIC; every other community stays E1. | Jente Houweling |
| 8 Oct 2026 | The JSON-LD context maps the fields to schema.org, DCTERMS, DCAT, SKOS, PAV and the FIP ontology; only 14 core terms and the class Digital object are the dataset's own (`https://w3id.org/fair-tox/terms#`). | Jente Houweling |
| 9 Oct 2026 | FAIRsharing record data, the FIP declarations and the FIP ontology are read when the dashboard and the curation sheet are built, and published with their retrieval date. The dataset stores only what is curated. | Jente Houweling |
| 9 Oct 2026 | Typing is simplified: every resource is an FSR with one type from the FIP ontology, chosen by the kind of resource, the type a FIP gives coming first. A database that indexes and serves records under stable identifiers is a registry, as in FIPs; the own class Digital object and second types are dropped, and the curation sheet offers only the 27 types the rule uses. | Jente Houweling |
| 9 Oct 2026 | Curation is done in the curation sheet only; the dashboard has no separate curation view. A release has no validation warnings: relations that FAIRsharing cannot hold are shown in the sheet rather than warned about, and a pending FAIRsharing match is a warning only for an included resource. | Jente Houweling |
| 9 Oct 2026 | Every field takes a term of schema.org, else of DCAT, and of the FIP ontology for FSR types and FIP declarations; the dataset defines no properties of its own. Controlled values are concepts of established vocabularies wherever one fits, preferring resources in the dataset, such as the IUPAC toxicology glossary; the other values are terms of the dataset, each linked to its closest concepts. Derived and curation fields stay out of the graph, and field and column names stay readable. This replaces the own terms of 8 Oct. | Jente Houweling |
| 9 Oct 2026 | A date is stored under the property of what it refers to, after DataCite's date types: publication `schema:datePublished`, release `dct:issued`, adoption `dct:dateAccepted`, FAIRsharing year `schema:dateCreated`, and no recorded basis `dct:date`. | Jente Houweling |
| 9 Oct 2026 | A resource with a confirmed FAIRsharing record keeps the record DOI as its identifier, as the FIP Wizard and the two toxicology FIPs do, although FAIRsharing describes the DOI as identifying its record; each resource states its identifier and homepage. | Jente Houweling |
| 9 Oct 2026 | The published dataset follows CODATA's CDIF Discovery profile 1.1, and its term lists the CDIF Concept Scheme profile 1.1; CI checks the dataset with CODATA's SHACL rules. An unknown maintenance status is not published. | Jente Houweling |
| 10 Oct 2026 | The creator types are stored as `creatorType` (formerly `stakeholders`) and published as qualified attributions (`prov:qualifiedAttribution`) whose role (`dcat:hadRole`) is the EFO or SIO concept: they say who made a resource, not what it is about (`dcat:theme`), and they are kinds of creator, not creators (`schema:creator`). | Jente Houweling |
| 10 Oct 2026 | Identifiers are written in full and the context sets no `@base`, which a context loaded by URL may not set. The FAIRsharing type is stored as `fairsharingType`, since `type` is schema.org's alias of `@type`. The IRIs under which the FIPs declare a resource are `schema:sameAs`, since SKOS mappings relate concepts. The catalog record names its maintainer, as in the CDIF examples. | Jente Houweling |
| 10 Oct 2026 | FAIRsharing's subjects and domains of a confirmed record are published on the FAIRsharing record that the resource links to (`schema:sameAs`): its subjects (subject areas) as `schema:about`, the property of the curated scope, and its domains (the kinds of data, entities and activities a record covers, some of them life-cycle activities such as study design) as `dcat:theme`, the property of the curated phases. They are FAIRsharing's statements: read when the dataset and the sheet are built, shown in grey columns of the sheet next to Scope and Span, and neither stored in the dataset nor read back. | Jente Houweling |
| 10 Oct 2026 | Versions and the changelog follow the Conventional Commits: release-please proposes each release as a pull request, and a release is made only from a commit that passed CI. | Jente Houweling |
| 10 Oct 2026 | Edits made in the curation sheet are read back daily and reach the dataset only through a reviewed pull request. | Jente Houweling |
| 10 Oct 2026 | The curation sheet puts what curators check first, in the order of the curation steps and ending with Reviewed by and Note; the context (identifiers, FAIRsharing and FIP data, derived fields, the manuscript columns) follows, folded. | Jente Houweling |
| 17 Oct 2026 | A mention in an ELIXIR Toxicology Community document documents toxicology use (I4). Curators tick the documents in the sheet (`mentionedIn`): the white paper (Martens et al. 2023), FAIRsharing's report on the collection of 3 Jul 2025 and the INTOXICOM workshop reports 1, 2, 3 and 5. The sheet also shows, computed, where each resource is found now (manuscript draft, FAIRsharing Toxicology collection, a toxicology FIP, co-author addition) in a Source column after URL, an exception to the layout of 10 Oct 2026, which replaces In FAIRsharing collection. | Jente Houweling |
| 18 Oct 2026 | A value is a proposal until a curator confirms its row, or relation, by putting initials in Reviewed by after checking every value up to Note; a process that changes a confirmed value empties Reviewed by. Nothing else is stored: `data/changes.csv` records each proposal under its process, each change made in the Sheet under the Reviewed by of its row or relation, and each confirmation as a change of Reviewed by. The data refresh reads the Sheet back three times a day, row by row: a row or relation with a problem, or one that would add an error or a warning, waits and is listed in the pull request. A new row gets a key typed by its curator; a key left empty is made from the name on import. | Jente Houweling |
| 18 Oct 2026 | The FSR types are the FSR typology of the FIP ontology as the ontology draws it, read from the ontology: the classes under FAIR Data Policy, FAIR specification and FAIR Supporting Technology, and one level below, that are not deprecated (31), with FAIR Implementation Community for communities. FAIR-Enabling Resource still follows from the type. Guidance, training material and statements on the FAIR principles are FAIR practices, and software takes its service type; the six resources typed FAIR training material, FAIR interpretation or the deprecated FAIR Supporting Software were retyped accordingly. This replaces the 27 types of 9 Oct 2026. | Jente Houweling |
| 18 Oct 2026 | A co-author's addition documents toxicology use (I4), like a mention in the manuscript or a community document. `data/changes.csv` is published with the code and cites the manuscript drafts by section and line; the drafts never enter the repository. | Jente Houweling |
| 18 Oct 2026 | Each line on the Relations tab carries a line version, as each row carries its row version. A relation changed in the dataset after the Sheet was made waits instead of being put back; a line whose resource, relation or target is edited replaces its relation; a deleted line leaves its relation unchanged and is listed in the pull request, since it cannot be told apart from a relation added after the Sheet was made. | Jente Houweling |
| 19 Oct 2026 | The curation sheet shows FAIRsharing's subjects and domains of a record beside the fields they help check, the subjects after Scope and the domains after the Span columns, an exception to the layout of 10 Oct 2026. | Jente Houweling |
| 19 Oct 2026 | The report of INTOXICOM workshop 4 counts as an ELIXIR Toxicology Community document too; its tick boxes in the sheet are read back like the others. | Jente Houweling |
| 20 Oct 2026 | The curation sheet records a toxicology resource's phases in one multi-select Phase column instead of Phase and three Span columns: the earliest chosen is its phase and sets the lane, and all chosen are its span. Its subdomains are chosen in one multi-select Sub-domains column instead of one tick column each. Reviewed by and Sub-domains come right after Name and URL, so that curators find the rows they signed and the resources of their subdomain. The dataset is unchanged. | Jente Houweling |
| 21 Oct 2026 | A relation must be possible: FAIRsharing allows its label between the registries of its two resources, a Tool or a Collection also counting as the registry of its FSR typology column, and implements also from a FAIR-Enabling Resource to a FAIR specification. A relation that is not possible is a warning, so it waits in the sheet and blocks a release; one that is possible but that FAIRsharing cannot hold is still only shown. This replaces the 9 Oct 2026 rule for relations FAIRsharing cannot hold. | Jente Houweling |
| 21 Oct 2026 | A seventh relation label, uses, is the dataset's own: "The subject uses the target." It is lineage, FAIRsharing cannot hold it, the possibility rule does not constrain it, and it does not count for Builds on FAIR. This amends the 3 Oct 2026 rule that relations use FAIRsharing's labels only. | Jente Houweling |
| 23 Oct 2026 | A resource takes every FSR type that applies, chosen in one multi-select FSR type column of the curation sheet: the types of the typology that the FIP's own description gives it when a toxicology FIP declares it, otherwise those its kind gives. It is a FAIR-Enabling Resource when one of its types is one. For a relation, a Tool or a Collection counts as the registry of each of its FSR typology columns. A FAIR Implementation Community has no other type. Rows declared in a toxicology FIP and not yet confirmed were given, as proposals, the other types of their FIP's description. This replaces the one type per resource of 9 Oct 2026 and amends the relation rule of 21 Oct 2026 to match. | Jente Houweling |
| 23 Oct 2026 | Each resource records who to contact about it, as the ORCID of a person or the ROR of an organisation (`contactPoint`, DCAT's `dcat:contactPoint`, as schema.org has none for a creative work), in a Contact column of the curation sheet after Creator. Creator still names the organisations that made the resource. | Jente Houweling |
| 23 Oct 2026 | When a relation appears on several lines of the Relations tab and exactly one of them is signed, the signed line decides; the unsigned copies are ignored and listed in the pull request, so a copy never has to be deleted. With no signed line, or more than one, all copies wait as before. | Jente Houweling |
| 31 Oct 2026 | The subdomains exposome and eco-toxicology are outside the scope of the manuscript, which reviews experimental and computational toxicology for the assessment of chemical risks to human health; the other subdomains are in scope. A resource whose subdomains are all outside scope stays included, in the dataset and in the dashboard's list, but is not drawn in the figure, like a FAIR Implementation Community. Which subdomains are outside scope is one setting, so that a subdomain can be brought into scope later. | Jente Houweling |
| 31 Oct 2026 | Every resource is checked against FAIRsharing when it enters the dataset, unless it is excluded: FAIRsharing's search for its names and its homepage's domain either gives a record to confirm or shows that FAIRsharing has none. | Jente Houweling |
| 1 Nov 2026 | The figure draws the Data integration lane above Data generation, next to Life sciences infrastructure. Only the order of the lanes changes: the phases keep their life-cycle order, so a resource's phase, span and lane are unchanged, and the curation sheet keeps its order. | Jente Houweling |
| 1 Nov 2026 | The curation sheet has a Principles tab that counts, per FAIR principle and scope, the included FAIR-enabling resources one of whose FSR types enables the principle in the FIP ontology, leaving out what the figure leaves out. Its formulas over the Resources tab keep it current. It assigns no principle to a resource: principles still come only from the FIP questions a resource is declared for. | Jente Houweling |
| 2 Nov 2026 | The subdomains follow who the community could represent: members of the ELIXIR Toxicology Community defined them before resources were collected, and co-authors working in each subdomain reviewed its resources. In vivo toxicology, the exposome and eco-toxicology were also proposed but no co-author represents them: in vivo toxicology is not a subdomain, its resources taking the other subdomains they serve, and the exposome and eco-toxicology are outside scope for this reason, which the record of 31 Oct 2026 did not state: their resources stay in the dataset but are left out of the figure and the analysis. | Jente Houweling |
| 4 Nov 2026 | Relations use FAIRsharing's labels only, as FAIRsharing documents them, which restores the 3 Oct 2026 rule: the label uses of 21 Oct 2026 is withdrawn. Its relations became implements where the resource uses a standard and implements is possible, as in WikiPathways' FAIRsharing record and for the RDF resources of the dataset; the others took FAIRsharing's most generic label for their pair, extends between databases and related_to otherwise. recommends is a policy pointing at a resource: it is not lineage and does not count for Building on FAIR. The definitions of extends, recommends, deprecates and related_to take FAIRsharing's wording. | Jente Houweling |
| 5 Nov 2026 | The FAIR principles of a resource are those its FSR types enable in the FIP ontology, as the sheet's Principles tab already counts them, which replaces the rule that principles come only from the FIP questions a resource is declared for (1 Nov 2026): a declaration shows that a community uses a resource, its question is one use among those the types enable. The dashboard's details name the declaring FIPs without their questions and link the FSR declaration, the nanopublication that declares the resource as a FAIR Supporting Resource. | Jente Houweling |
| 5 Nov 2026 | The field scope is renamed origin: it says where a resource comes from, the layer that others build on, and scope collided with the scope of the manuscript. Values, IRIs (`schema:about`) and lanes are unchanged; the change log keeps the old field name in its earlier rows. | Jente Houweling |
| 6 Nov 2026 | The subdomain in vitro toxicology is renamed conventional toxicology, which covers in vivo and in vitro studies, so that resources for in vivo studies can take it; having no outside concept, it is a term of the dataset, `skos:narrowMatch` Wikidata In vitro toxicology. Regulatory toxicology is no longer a subdomain: the resources that had it keep their other subdomains. | Jente Houweling |
| 12 Nov 2026 | The relation label uses is allowed again as the dataset's own label: "The subject uses the target." It is lineage, FAIRsharing cannot hold it, the possibility rule does not constrain it, and it does not count for Building on FAIR. This amends the 4 Nov 2026 rule that relations use FAIRsharing's labels only. Of the 22 relations relabelled on 4 Nov 2026, the three that a co-author had assigned and signed as uses, each from a resource to RDF, are uses again with that signature; the other 19 keep the FAIRsharing label they took. | Jente Houweling |
| 12 Nov 2026 | The criteria are reworded after a pass through the curation sheet with a co-author. A publication, guideline or standard is a resource (I1), so a guideline that standardises how an experiment is run is included as a policy, and E8 is withdrawn. A Wayback Machine URL identifies a resource whose URL no longer resolves (I2, E3). A resource has to support making data or metadata findable, accessible, interoperable or reusable (I5). E1 speaks of named resources or research outputs. E2 covers only a principle, framework, concept, opinion, strategy, plan or roadmap that does not have the potential to provide a basis for the development of FAIR supporting resources; methods, approaches and publications are no longer excluded by it. E5 is withdrawn. E7 says what chemical toxicology does not include here. E5 and E8 keep their meaning for the rows that still carry them and are no longer assigned. | Jente Houweling |
| 14 Nov 2026 | A single data usage licence is not a row of its own: the SPDX License List, which lists it, covers it (E6). The MIT License and the Open Data Commons Open Database License, both declared in the PARC Toxicology FIP, are excluded so. | Jente Houweling |
| 15 Nov 2026 | The dashboard draws a resource whose subdomains are all outside scope when a visitor chooses one of its subdomains; without that choice it stays in the list only, and the figure and the analysis leave it out as before. A visitor who chose exposome saw 6 of its 23 resources. | Jente Houweling |
| 16 Nov 2026 | The data refresh runs once a week, on Monday, instead of three times a day (18 Oct 2026), which puts less load on FAIRsharing, read in the same run. A read-back can also be started by hand. | Jente Houweling |
| 20 Nov 2026 | The dashboard changes only with a release, once for each version, and its repository makes the release that Zenodo archives, so the dashboard shows the version Zenodo holds and links its DOI. Until now every merge to main changed the dashboard and its release was made by hand, which was once missed. | Jente Houweling |
| 20 Nov 2026 | The middle number of a version rises when the data changed and the last number for any other change (dashboard, code, documentation), because the data matter most to who cites the dataset. Until 1.2.0 a new feature raised the middle number and a data refresh the last. | Jente Houweling |
| 23 Nov 2026 | The dashboard gets a Network view: the resources of the timeline that have a relation to another of them, placed by their relations with the force layout of Cytoscape.js from a fixed start, so that the picture is the same at every visit. Colour gives the infrastructure as in the timeline, the regulatory infrastructure in its own colour, and size the number of relations; a resource that is dragged returns to its place. Cytoscape.js is shipped with the dashboard, unchanged, so that the page and the copy Zenodo archives need no other website. The labels of toxicology resources building on FAIR are no longer set in italics; the details of a resource still state it. | Jente Houweling |
| 26 Nov 2026 | Each change in `data/changes.csv` has its own UUID, made when it is logged and never changed: date, round, key and field together do not identify a change, and a whole line changes when it is corrected. The changes logged earlier got theirs on 26 Nov 2026. | Jente Houweling |
| 12 Dec 2026 | A curator can add a relation by drawing it between two dots of the Network view on their own computer (`fairtox edit`): it takes only a label that adds no error or warning, is signed with the curator's initials with evidence curator, and is logged with source network editor; its line is written to the Sheet the same day. | Jente Houweling |
| 12 Dec 2026 | In the Network view the FIP declarations switch, the same as in the timeline, draws the FAIR Implementation Profiles as outlined dots, adds their declarations as dotted lines and moves every dot, in a glide, to a second layout made by the same rule with the declarations counted as lines; the layout by relations alone does not change. A dot's size still counts its relations only. | Jente Houweling |
| 12 Dec 2026 | The Network view is laid out on a copy off screen, without the library's fit to a box, and scaled the same in both directions: the layout keeps its proportions and is the same on every screen. It opens grouped by origin: each of the four origins of its colours (generic, life sciences, toxicology, regulatory) is a fixed, invisible dot in a row, in that order, and a spring ties each resource to its own; the layout itself is the same, and the grouping can be switched off. Ungrouped, the network is turned so that its longest direction lies along the width. A layout with the FIP declarations follows the one without: turned and mirrored to lie closest to it (Procrustes alignment) when ungrouped, mirrored top to bottom at most when grouped. Small separate groups stand beside or below the network, whichever leaves it larger. Grouping by subdomain is left out: a resource can have several subdomains or none, and the Subdomain filter shows one at a time. | Jente Houweling |
| 17 Dec 2026 | The Network view can also draw the resources of each origin, or of each resource type, on a circle of their own: the CiSE layout (Dogrusoz et al. 2013) through cytoscape-cise, an existing layout method, orders the resources on each circle to reduce crossing lines and places the circles by their relations. It is shipped with the dashboard, unchanged, with the files it needs and their licences. Its random numbers start alike at every run, so that the picture is the same at every visit; dots on a circle stand 6 units apart instead of 12.5, so that they do not overlap at the sizes the view draws. It is turned and aligned as the ungrouped layout is. A filter in a circle view lays the resources it leaves out again by the same rule, aligned with the layout of all, and the dots glide there; in the other arrangements a filter still moves no dot. | Jente Houweling |
| 17 Dec 2026 | The Network view opens without the FIP declarations, as the timeline does; the FIP declarations switch shows them. | Jente Houweling |
| 18 Dec 2026 | A dot in the Network view is 10 to 20 units wide, in step with its number of relations as Cytoscape.js maps a value (mapData), instead of 8 to 39 units with its area in step, so that the most related resources do not dwarf the others. | Jente Houweling |
| 18 Dec 2026 | One more circle view: by FIP, a circle for each FIP with the resources it alone declares, a resource that two FIPs declare standing free between them, and the other resources on a circle for each origin. Choosing the circles by FIP switches the FIP declarations on. | Jente Houweling |
| 18 Dec 2026 | In the circle views a line within a circle is drawn faint and thin, so that the lines between circles, which may cross a circle, stand out; the lines of a selected resource are drawn in full. | Jente Houweling |
| 18 Dec 2026 | The circles by FIP are taken out of the Network view for now; the FIP declarations switch still shows the declarations in every arrangement. | Jente Houweling |
| 12 Dec 2026 | About reports screening outcomes for overlapping sources. Each FIP contributes its declaring community and declared resources. Expert contributions comprise the initial inventory and candidates outside the collection and FIP sets. Mentions in the white paper, each published INTOXICOM report and the FAIRsharing community report count separately. | Proposed |
| 12 Dec 2026 | About counts each toxicology resource on the default timeline once per applicable data life cycle phase and subdomain and once for its full span. Links to shared infrastructure comprise implements, extends or profiles relations to generic or life science resources on that timeline, irrespective of publication year. The Building on FAIR criterion is unchanged. Confirmation counts use the initials on each included resource or relation independently. | Proposed |
| 12 Dec 2026 | About distinguishes the origins of linked resources. A toxicology resource linked to both origins counts once in their union. For life science targets, each relation type and the overall total report distinct subjects, distinct targets, links and links with recorded confirmation. | Proposed |
| 13 Dec 2026 | The Source filter and the sources in resources.csv are the sources About counts, defined once: the FAIRsharing Toxicology collection, each FIP with its declaring community and declared resources, each published community document that mentions the resource, and domain experts. A FIP is no longer a source of itself, and the published documents that mention a resource are published with it. | Jente Houweling |
| 22 Dec 2026 | The exclusion reasons are numbered E1 to E6, as the manuscript numbers them, without the two codes withdrawn on 12 Nov 2026. A duplicate, version or component of another row is E5 (E6 until now) and a resource outside chemical toxicology is E6 (E7 until now). The three rows that still carried a withdrawn code take the nearest reason: Europe PMC and OpenAlex, excluded for no documented toxicology use (E5 until now), take E6, and MIAME/Tox, excluded as a test method or guideline (E8 until now) and covered by ArrayExpress, takes E5; its Reviewed by is kept, and the co-author who confirmed it is asked to confirm the new reason. A row's note that named a renumbered code names its new number. The earlier rows of this record, the lines of `data/changes.csv` dated before 22 Dec 2026 and every release whose criteria list E1 to E8 keep the earlier numbers. | Jente Houweling |
| 23 Dec 2026 | A relation that FAIRsharing holds between two included resources under a child label is recorded under the parent label of FAIRsharing's label list: accepts and outputs as implements, shares_code_with and shares_data_with as related_to. Its evidence is FAIRsharing and its note gives FAIRsharing's own label. The 29 such pairs in the read of 15 Dec 2026 that the dataset did not relate are added through the curation sheet, signed JH. This amends the data dictionary's reading of 4 Nov 2026 that these four labels are not used and returns to its reading of 21 Oct 2026. | Jente Houweling |
| 23 Dec 2026 | The three data life cycle phases are defined as the manuscript defines them. Data generation: planning, conducting and documenting individual studies, and depositing the resulting data with their scientific context. Data integration: harmonising and combining research outputs across studies, test systems, stressors, exposures and endpoints, and linking these outputs to mechanistic knowledge and computational models. Regulatory assessment: identifying, evaluating and reporting toxicological evidence and associated methods in relation to a specific regulatory question. Only the definitions change: the phase and span of every resource stay as they are. | Jente Houweling |
| 27 Dec 2026 | A resource can carry a short name, the abbreviation or short form it is known by, in a sheet column of its own. The figure shows it, else the name; until now it used a long name's first alias when that looked like a short name. A curator does not coin a short name: without a known one the column stays empty. | Jente Houweling |
| 28 Dec 2026 | The print figure of the timeline draws the relations of any type that involve a toxicology resource, without the lineage relations that a chain of drawn ones implies, as before: the figure script switches off the relations among generic and life science resources under Relations between. A directed relation, of any type but related_to, between two toxicology resources is bold and lies over the others, which are light; the regulatory lane counts as toxicology, as under Relations between. A line has no arrowhead and runs from the end of the earlier resource's name to the later resource; of a few fixed curves it takes the first that crosses the fewest other markers. The toxicology lanes carry their phase names. On screen the timeline draws every relation, as before. | Jente Houweling |
| 28 Dec 2026 | A second print figure draws every relation between the resources of the timeline, each origin on a circle of its own, at the places of the Relations view. Its lines follow the rule of the print figure of the timeline: a directed relation between two toxicology resources is bold, any other light, and a line has the colour of the upper origin it joins. A resource with at least ten relations has its name. | Jente Houweling |
| 28 Dec 2026 | The origin Generic is renamed Domain-agnostic, and its lane Generic infrastructure Domain-agnostic infrastructure, in the dataset, its vocabulary, the queries, the dashboard, the figures and the curation sheet, so that these resources have one name everywhere. Only the name changes: the resources, their definition and the FAIRsharing subject the origin is linked to (Subject Agnostic) stay. The earlier rows of this record, the lines of `data/changes.csv` dated before the rename, curators' notes and every earlier release keep the earlier name. | Jente Houweling |
| 28 Dec 2026 | The print figure of the timeline leaves the phases out: Data integration and Data generation have no names and no line between them and read as one toxicology lane, the resources of the first above those of the second. The regulatory lane stays a lane of its own, without its phase name. This amends the first row of 28 Dec 2026, by which these lanes carried their phase names. On screen nothing changes. | Jente Houweling |
| 28 Dec 2026 | The print figure of the timeline names the phases again, in the style of the screen: in italics above their lanes, smaller than before and not bold, with a thin line between them. This withdraws the previous row, by which print left them out. | Jente Houweling |
| 29 Dec 2026 | Relations use FAIRsharing's labels only, as FAIRsharing documents them: the label uses, allowed again on 12 Nov 2026, is withdrawn, which restores the rule of 4 Nov 2026. Of its 70 relations, 58 took the label FAIRsharing documents for their kind of pair: implements where a database or tool uses a standard, extends where a standard builds upon another, recommends where a policy recommends a resource, and related_to otherwise, also where two resources share data, which FAIRsharing calls shares_data_with (rule of 23 Dec 2026, the note naming that label). Twelve were removed: for nine, between a policy and a standard or database, FAIRsharing has only recommends, which did not hold, and no label of the dataset's own is made for them; three were not confirmed by their source. A uses relation that took a new label lost its initials, so that a curator confirms the label. Where FAIRsharing relates two included resources that the dataset relates under another label, its label replaces the dataset's: BioStudies and ArrayExpress, deprecates until now, are related_to, as FAIRsharing gives shares_data_with. | Jente Houweling |
| 30 Dec 2026 | The dashboard gets an Inheritance view, between the FER typology and the Relations view, drawn with the same dots: of the relations implements, extends, profiles and related_to, its first drawing shows those between a life science resource and a toxicology resource, and its second those between two toxicology resources; recommends and deprecates are not drawn. Life science resources are grouped by the FER types they are, one group for each combination, a resource that is no FAIR-Enabling Resource by its own type; toxicology resources by subdomain, those with several subdomains or none in groups of their own. In the first drawing a resource stands, within its group, where the resources it is linked to are on average (the barycentre method), so that few lines cross; in the second, the resources of a subdomain change places for as long as that shortens the lines. Either order is found once on the whole drawing and kept under every filter. Colour gives the origin alone; a thick line is extends or profiles, a thin line implements and a dotted line related_to. The Relations view opens ungrouped, which amends the row of 12 Dec 2026 by which it opened grouped by origin, and the timeline opens without its relations, which the Show relations switch draws; the figure script switches them on. In both views neither a resource nor the image can be dragged, and the image stays where it is when a resource is chosen instead of moving to it, which amends the row of 23 Nov 2026 by which a dragged resource returned to its place. The table under the timeline that listed the resources of the chosen subdomains by FER type is taken out: the Inheritance view shows what the subdomains build on. | Jente Houweling |
| 31 Dec 2026 | Two views of the dashboard get another name and, with it, another address: `#subdomain-comparison` and `#network` open them, `#inheritance` and `#relations` no longer do. Nothing else about them changes. The Inheritance view of 30 Dec 2026 is named Subdomain comparison: in an ontology, inheritance means that a class takes over what its parent class has, which the view does not show. The Relations view is named Network again, its name of 12 Dec 2026: three views draw relations now, and this one draws them as a network. A line between two resources is still called a relation, FAIRsharing's word. | Jente Houweling |
| 31 Dec 2026 | With Show relations switched off, as it is when the timeline opens, the timeline draws the relations of a selected resource and no others; closing the details takes them away. This amends the row of 30 Dec 2026, by which only the switch drew relations. The export for publication still follows the switch alone. | Jente Houweling |
| 31 Dec 2026 | In the first drawing of the Subdomain comparison, a group of life science resources names its FER types and, behind them in brackets, the FAIR principles that those types enable in the FIP ontology, as the FER typology view pairs them. The groups of the Interoperable principles stand together, followed by those of the Findable principles, which leaves the number of lines that cross about the same. | Jente Houweling |
| 31 Dec 2026 | In the Subdomain comparison, the name of a group says what it means under the mouse, in the tooltip of the other views: a subdomain as the glossary defines it, an FSR type as the FIP ontology defines it (`skos:definition`). Neither text is worded here. | Jente Houweling |
| 31 Dec 2026 | The two drawings of the Subdomain comparison are also a print figure, in two panels at one scale, with the places, the lines and the names they have on the page when nothing is filtered or selected; only the names of the groups are larger. It has no panel letters and no key: a thick line extends or profiles, a thin one implements, a dotted one is related to. Like the other print figures, it is redrawn by every build of `main`, so that it follows a data refresh. | Jente Houweling |
| 1 Jan 2027 | For consistency with the timeline, the Network and the Subdomain comparison, the FER typology view sets the toxicology resources that are only for regulatory assessment apart from the other toxicology resources, as a fourth bar in the same purple. Their origin in the dataset stays toxicology. Figure 2b shows the same; Figure 2 keeps the three origins of the dataset. | Jente Houweling |
| 1 Jan 2027 | Each of the two drawings of the Subdomain comparison has its own address, made from its name: `#from-the-life-sciences` and `#within-toxicology`. `#subdomain-comparison` still opens the view, with the first drawing. | Jente Houweling |

## 9. Limitations

- No co-author represents the exposome or eco-toxicology. Their resources stay in the dataset but are left out of
  the figure and the analysis.
- The manuscript is a draft; line references refer to the frozen version, and later drafts may name other resources.
- The FAIRsharing collection is curated by its maintainers and changes over time; the retrieval date is published
  with the dashboard and the dataset.
- First-publication dates depend on what is documented; some can only be bounded.
- Mentions in the community documents are ticked by curators, not extracted systematically; FAIRsharing's report
  lists its records only in figures.
- Who typed a value in the Sheet is taken from Reviewed by; the Sheet's version history is the full record.
- A release's dashboard and figure cannot be rebuilt identically later: FAIRsharing, the FIP declarations and the FIP
  ontology are read when they are built, and published with their retrieval dates. Each published build is kept in
  the history of the dashboard's repository.
- A read-back can be replayed from its exported sheet, which the data refresh keeps for 90 days; dates are checked
  against the day of the run.
- FSR types, phases and spans are proposals until the co-authors confirm them, and a judgement for resources with
  several roles or uses; creator types depend on what is documented about the makers. All are recorded per resource
  so they can be checked and revised.
- Principles follow from the FSR types, as the FIP ontology states which principles each type enables; whether a
  resource serves them in practice is not assessed.