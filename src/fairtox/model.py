"""The dataset of record: vocabularies, JSON-LD context, lane rule, load/save, validation and change log.

Every command reads and writes `data/fair-tox-ecosystem.jsonld` through this module, so every write is normalised,
validated and (for curated fields) logged in `data/changes.csv`. Paths are relative to the repository root, which is
where the commands are run.
"""
import copy
import csv
import datetime as dt
import functools
import hashlib
import json
import os
import re
import tempfile
import uuid

import rdflib
from rdflib import DCTERMS, OWL, RDF, RDFS, SKOS, Literal, URIRef

from fairtox import __version__, web

DATASET = 'data/fair-tox-ecosystem.jsonld'
CHANGES = 'data/changes.csv'
BASE = 'https://w3id.org/fair-tox/dataset'
TERMS = 'https://w3id.org/fair-tox/terms#'
FIP = 'https://w3id.org/fair/fip/terms/'
# The FIP ontology, read from its IRI as Turtle (served by Nanodash) and kept in the local cache. The types were
# checked against FIP_ONTOLOGY_VERSION; check() warns when the ontology has moved on.
FIP_ONTOLOGY = 'build/fip/fip-ontology.ttl'
FIP_ONTOLOGY_VERSION = 'FIP Ontology version 20260227'
NANOPUB_RE = re.compile(r'^https?://(w3id|purl)\.org/np/')
COLLECTION_ID = 3496
COLLECTION_DOI = 'https://doi.org/10.25504/FAIRsharing.f60a10'
DOI = 'https://doi.org/10.5281/zenodo.24215047'   # the dataset on Zenodo: this DOI stands for all its versions
# the paper that describes the dataset, a preprint on ChemRxiv (its DOI record of 30 Nov 2026; only the version DOI
# resolves)
PREPRINT = {'url': 'https://doi.org/10.26434/chemrxiv.15013000/v1',
            'title': '10 years of FAIR implementation in Toxicology', 'server': 'ChemRxiv', 'year': 2026}
FAIRSHARING_CREDIT = ('Contains information from FAIRsharing (https://fairsharing.org), licensed CC BY-SA 4.0 '
                      '(https://creativecommons.org/licenses/by-sa/4.0/).')

# ---- controlled vocabularies: value -> definition ------------------------------------------------------------------

DECISION = {
    'include': 'Meets all inclusion criteria (I1-I5 in docs/inclusion-criteria.md).',
    'exclude': 'Fails a criterion; the exclusion reason says which.',
    'undecided': 'Not yet screened, or left for the co-authors to decide.',
}
EXCLUSION = {
    'E1': 'Organisation, project, initiative, consortium, community or event, not a resource. Each of its named '
          'resources or research outputs gets its own row.',
    'E2': 'Principle, framework, concept, opinion, strategy, plan or roadmap that does not have the potential to '
          'provide a basis for the development of FAIR supporting resources.',
    'E3': 'Unnamed or not identifiable (no homepage or DOI), and not found in the Wayback Machine.',
    'E4': 'Never publicly available.',
    'E5': 'No documented toxicology use. Withdrawn on 12 Nov 2026: no longer assigned.',
    'E6': 'Duplicate, version or component of another row (see Covered by).',
    'E7': 'Outside chemical toxicology, which here does not include adverse events, preclinical safety testing of '
          'pharmaceuticals, pesticides and veterinary medicines, or drug safety related to product manufacturing '
          'and R&D.',
    'E8': 'Test method or guideline that standardises an experiment rather than data or metadata. Withdrawn on '
          '12 Nov 2026: no longer assigned.',
}
# FAIRsharing registry and record type (id) behind each type label; Tool is ours, FAIRsharing registers no software.
TYPES = {
    'Standard: model/format': ('Standard', 'model_and_format', 4, 'Data or metadata model, schema, exchange format.'),
    'Standard: terminology artefact': ('Standard', 'terminology_artefact', 6,
                                       'Ontology, controlled vocabulary, thesaurus or glossary.'),
    'Standard: reporting guideline': ('Standard', 'reporting_guideline', 7,
                                      'Minimum information checklist or reporting template.'),
    'Standard: identifier schema': ('Standard', 'identifier_schema', 8, 'Identifier scheme or resolver.'),
    'Standard: principle': ('Standard', 'principle', 17, 'Published set of principles with a reusable artefact.'),
    'Database: repository': ('Database', 'repository', 1, 'Archive that accepts data deposits.'),
    'Database: knowledgebase': ('Database', 'knowledgebase', 2, 'Curated knowledge resource or data portal.'),
    'Database: knowledgebase and repository': ('Database', 'knowledgebase_and_repository', 3,
                                               'Both a curated knowledge resource and an archive.'),
    'Policy: journal': ('Policy', 'journal', 9, 'Data policy of a journal.'),
    'Policy: journal publisher': ('Policy', 'journal_publisher', 10, 'Data policy of a publisher.'),
    'Policy: society': ('Policy', 'society', 11, 'Policy or guidance of a learned society.'),
    'Policy: funder': ('Policy', 'funder', 12, 'Data policy of a funder.'),
    'Policy: project': ('Policy', 'project', 13, 'Policy or guidance issued by a project.'),
    'Policy: institution': ('Policy', 'institution', 14,
                            'Policy or guidance issued by an institution or agency, such as OECD guidance.'),
    'Collection': ('Collection', 'collection', 15, 'Curated collection of standards, databases and policies.'),
    'Tool': ('Tool', None, None, 'Software or service; FAIRsharing does not register these.'),
}
# FAIRsharing's registries in its own words, without its examples: Getting started, "What belongs in FAIRsharing?",
# https://fairsharing.gitbook.io/fairsharing (read 12 Dec 2026). Tool is ours.
REGISTRIES = {
    'Standard': 'Standards, including reporting guidelines, terminology artefacts (ontologies, controlled vocabularies), '
                'identifier schemas, and models and formats.',
    'Database': 'Databases, including knowledgebases and repositories.',
    'Policy': 'Data policies, including those from journals, journal publishers, funders and other organisations.',
    'Collection': 'Groupings of records across the standards, databases and policies registries, collated according '
                  'to specific criteria.',
    'Tool': TYPES['Tool'][3],
}
# Where a resource comes from: the layer that others build on.
ORIGIN = {
    'Generic': 'Infrastructure not specific to a research domain, including FAIR resources such as the FIP.',
    'Life Sciences': 'Life-science infrastructure, not specific to toxicology, that toxicology uses.',
    'Toxicology': 'Made for toxicology, including toxicology instances of generic resources.',
}
# Who created a toxicology resource; several may apply. Information, plotted as an alternative lane layout.
STAKEHOLDER = {
    'Wet-lab research': 'Made by experimental (wet-lab) researchers, mostly academic.',
    'In silico research': 'Made by computational researchers: modellers, AOP, PBK, QSAR, informatics and data '
                          'stewards.',
    'Regulator': 'Made by a regulatory agency or intergovernmental body, such as OECD, EFSA, ECHA or US EPA.',
}
# The lifecycle phase of a toxicology resource: the phase it acts on; if several, the earliest at which it must be
# applied. Every phase it acts on is recorded as its span.
PHASES = {
    'Data generation': 'Supports the planning of individual toxicology studies, the recording of their results and '
                       'study context (metadata, protocols, data processing) and the deposition of study-level '
                       'datasets linked to that context.',
    'Data integration': 'Supports the linking of existing research output from different studies across test '
                        'systems, stressors, exposures and endpoints, with mechanistic knowledge and models; includes '
                        'the derivative objects this produces.',
    'Regulatory assessment': 'Supports the reporting of studies for regulatory submission and the identification and '
                             'evaluation of toxicology research outputs for a specified regulatory question.',
}
LANE_DEF = {
    'Generic infrastructure': 'Resources not specific to a research domain.',
    'Life sciences infrastructure': 'Life-science resources, not specific to toxicology, that toxicology uses.',
    **{p: f'Toxicology resources whose earliest phase is {p.lower()}; it {d[0].lower()}{d[1:]}' for p, d in PHASES.items()},
}
LANES = list(LANE_DEF)
TOX_LANES = LANES[2:]
LANE_OF_PHASE = dict(zip(PHASES, TOX_LANES))
# The figure draws data integration above data generation (criteria, section 6); the phases keep their life-cycle order.
FIGURE_LANES = LANES[:2] + ['Data integration', 'Data generation', 'Regulatory assessment']
# The alternative layout of the toxicology lanes: by creator type, with one lane for resources made jointly.
CREATOR_LANE_DEF = {
    'Made by wet-lab research': 'Toxicology resources made by wet-lab research only.',
    'Made by in silico research': 'Toxicology resources made by in silico research only.',
    'Made by regulators': 'Toxicology resources made by regulators only.',
    'Made jointly': 'Toxicology resources made by two or more creator types together.',
}
CREATOR_LANE_OF = dict(zip(STAKEHOLDER, CREATOR_LANE_DEF))
# Relation labels that make a toxicology resource count as building on FAIR when they point to a Generic resource;
# recommends is a policy pointing at a resource, not a derivation.
BUILDS_ON = ('implements', 'extends', 'profiles')
FAIR_PUBLISHED = 2016   # the FAIR guiding principles: only later resources can build on FAIR
SUBDOMAINS = {
    'conventional toxicology': 'Toxicology studied in vivo, in living organisms, or in vitro, in the laboratory, '
                               'usually with isolated organ, tissue, cell or biochemical systems (after IUPAC, 1993, '
                               'doi:10.1351/pac199365092003).',
    'nanotoxicology': 'Data generation.',
    'exposome': 'Data generation.',
    'eco-toxicology': 'Data generation.',
    'toxicogenomics': 'Integration and tools.',
    'AOP-based mechanistic knowledge': 'Integration and tools.',
    'computational and predictive toxicology': 'Integration and tools.',
}
# Sub-domains outside the scope of the manuscript (criteria, section 6); the others are in scope. A resource whose
# sub-domains are all outside it is listed on the dashboard but not drawn. Empty the tuple to draw them again.
OUTSIDE_MANUSCRIPT_SCOPE = ('exposome', 'eco-toxicology')
DATE_BASIS = {
    'publication': 'Online publication of the paper that first describes the resource.',
    'release': 'First public release or launch.',
    'adoption': 'Official adoption or publication of guidance or policy.',
    'FAIRsharing year': "FAIRsharing's year of creation, used only when nothing better was found.",
}
MAINTAINED = {
    'active': 'Maintained and available.',
    'discontinued': 'No longer maintained or available (shown with a dagger).',
    'in development': 'Not yet released in a stable form.',
    'unknown': 'Status could not be established.',
}
MANUSCRIPT = {
    'cited': 'Named in the manuscript text with a reference.',
    'named': 'Named in the manuscript text without a reference.',
    'comment only': 'Named only in a comment or to-do note of the manuscript.',
    'absent': 'Not in the manuscript.',
}
# The ELIXIR Toxicology Community documents whose mentions curators tick (criteria, section 2).
ETC_DOCUMENTS = {
    'Whitepaper': 'Martens et al. 2023, "ELIXIR and Toxicology: a community in development", F1000Research, '
                  'doi 10.12688/f1000research.74502.2.',
    'FAIRSharing': "FAIRsharing's report on the ELIXIR Toxicology Community collection, 3 Jul 2025, "
                   'doi 10.5281/zenodo.15799783.',
    **{f'INTOXICOM {n}': f'Report of INTOXICOM workshop {n}: {c}.' for n, c in enumerate((
        'Martens et al. 2024, BioHackrXiv, doi 10.37044/osf.io/un2rw',
        'Bonatto Minella et al. 2026, BioHackrXiv, doi 10.37044/osf.io/64dfv_v1',
        'Bünger et al. 2026, BioHackrXiv, doi 10.37044/osf.io/u3fnh_v1',
        'Martens et al., draft, github.com/TGX-UM/INTOXICOM_Workshop_4',
        'Evelo et al. 2026, BioHackrXiv, doi 10.37044/osf.io/zf2qj_v1'), 1)},
}
MATCH = {
    'confirmed': 'The FAIRsharing record is this resource.',
    'to check': 'A FAIRsharing record was proposed and needs a curator.',
    'no record': 'FAIRsharing has no record for this resource.',
}
# The FAIRsharing record-association labels used here (id, lineage, definition), read "subject label target": ids from
# GET https://api.fairsharing.org/record_association_labels (18 Oct 2026), meanings from FAIRsharing's pages on
# relations by record type, https://fairsharing.gitbook.io/fairsharing/associated-records (read 4 Nov 2026). The last
# label, uses, is the dataset's own: FAIRsharing has none for a resource that uses another.
RELATIONS = {
    'implements': (1, True, 'The subject implements the standard or FAIR specification.'),
    'extends': (8, True, 'The subject extends or builds upon the target.'),
    'profiles': (7, True, 'The standard is a profile of the target standard.'),
    'recommends': (11, False, 'The data policy recommends the target.'),
    'deprecates': (9, True, 'The target has been retired and is no longer actively maintained.'),
    'related_to': (4, False, 'The resources are related; no more precise label applies.'),
    'uses': (None, True, 'The subject uses the target.'),
}
# Registry pairs FAIRsharing allows per label (GET https://api.fairsharing.org/record_associations/allowed, checked
# 18 Oct 2026).
ALLOWED = {
    'implements': {('Database', 'Standard')},
    'extends': {('Database', 'Database'), ('Standard', 'Standard'), ('Policy', 'Policy')},
    'profiles': {('Standard', 'Standard')},
    'recommends': {('Policy', 'Database'), ('Policy', 'Standard'), ('Policy', 'Collection')},
    'deprecates': {('Database', 'Database'), ('Standard', 'Standard'), ('Policy', 'Policy'),
                   ('Collection', 'Collection')},
    'related_to': {('Database', 'Database'), ('Database', 'Standard'), ('Standard', 'Standard'),
                   ('Standard', 'Database'), ('Policy', 'Policy')},
}
# FIP ontology properties, used as is: a FIP row is declared-by its community, and each FIP Declaration added to it
# when the site is built (dct:hasPart) declares-...-of a target. Not lineage and not enterable in FAIRsharing.
FIP_PROPERTIES = {
    'declares-current-use-of': 'The FIP declares that its community uses the target.',
    'declares-planned-use-of': 'The FIP declares that its community plans to use the target.',
    'declares-planned-development-of': 'The FIP declares that its community plans to develop the target.',
    'declares-planned-replacement-of': 'The FIP declares that its community plans to replace the target.',
    'declared-by': 'The FIP is declared by the target, a FAIR Implementation Community.',
}
EVIDENCE = {
    'manuscript': 'Stated in the manuscript.',
    'FAIRsharing': 'Asserted by FAIRsharing.',
    'literature': 'Stated in the literature or on the resource website.',
    'curator': 'Added by a curator.',
    'FIP': 'Declared in a FAIR Implementation Profile.',
}
# FSR types (fsrType): every type of the FSR typology of the FIP ontology that applies, or FAIR Implementation Community
# alone for a community (see fsr_offered). The typology, as the ontology draws it, has a column for each of these classes.
FSR, FER, FIC = FIP + 'FAIR-Supporting-Resource', FIP + 'FAIR-Enabling-Resource', FIP + 'FAIR-Implementation-Community'
TYPOLOGY = [FIP + t for t in ('FAIR-Data-Policy', 'FAIR-Specification', 'FAIR-Supporting-Technology')]
# The FAIRsharing registries a Tool or a Collection may also count as for ALLOWED: those of its FSR typology columns.
COLUMN_REGISTRY = dict(zip(TYPOLOGY, ('Policy', 'Standard', 'Database')))

VOCABULARIES = {
    'decision': DECISION, 'exclusionReason': EXCLUSION, 'fairsharingType': {k: v[3] for k, v in TYPES.items()},
    'origin': ORIGIN, 'phase': PHASES, 'creatorType': STAKEHOLDER, 'lane': LANE_DEF, 'creatorLane': CREATOR_LANE_DEF,
    'subdomains': SUBDOMAINS, 'dateBasis': DATE_BASIS, 'maintained': MAINTAINED, 'manuscript': MANUSCRIPT,
    'fairsharingMatch': MATCH, 'hadRole': {k: v[2] for k, v in RELATIONS.items()}, 'declaration': FIP_PROPERTIES,
    'evidence': EVIDENCE, 'mentionedIn': ETC_DOCUMENTS,
}

# ---- JSON-LD shape ---------------------------------------------------------------------------------------------------

SCHEMA = rdflib.Namespace('http://schema.org/')   # as schema.org's own JSON-LD context and CDIF write it
# Controlled values that are outside concepts: the graph uses their IRIs and the dataset defines no term for them.
NCIT_TOXICOLOGY = 'http://purl.obolibrary.org/obo/NCIT_C17206'
IUPAC = 'https://doi.org/10.1351/goldbook.'   # IUPAC Gold Book, which holds the IUPAC glossary of terms used in toxicology
T4FS, EDAM, MESH = 'http://purl.obolibrary.org/obo/T4FS_', 'http://edamontology.org/', 'http://id.nlm.nih.gov/mesh/'
WIKIDATA = 'http://www.wikidata.org/entity/'
VHP = 'https://vhp4safety.github.io/glossary#'   # VHP4Safety glossary
SAME = {
    'origin': {'Generic': 'http://www.fairsharing.org/ontology/subject/SRAO_0000401',   # FAIRsharing's subjects
              'Life Sciences': 'http://aims.fao.org/aos/agrovoc/c_4318', 'Toxicology': NCIT_TOXICOLOGY},
    'subdomains': {'nanotoxicology': IUPAC + '15908', 'eco-toxicology': MESH + 'D054750',
                   'exposome': MESH + 'D000081413', 'toxicogenomics': 'http://purl.obolibrary.org/obo/NCIT_C20179',
                   'AOP-based mechanistic knowledge': MESH + 'D000073931',
                   'computational and predictive toxicology': IUPAC + '15583'},
    'creatorType': {'Wet-lab research': 'http://www.ebi.ac.uk/efo/EFO_0009741',       # experimental scientist
                     'In silico research': 'http://www.ebi.ac.uk/efo/EFO_0009742',     # computational scientist
                     'Regulator': 'http://semanticscience.org/resource/SIO_000619'},   # regulatory authority
    'maintained': {'in development': 'http://purl.org/adms/status/UnderDevelopment',
                   'discontinued': 'http://publications.europa.eu/resource/authority/dataset-status/DISCONT',
                   'unknown': 'http://purl.obolibrary.org/obo/NCIT_C17998'},   # left out of the published dataset
}
# Lists with values that have no outside concept, and so terms of ours, each list a concept scheme with this definition.
TERM_SETS = {
    'phase': 'Data life-cycle phases that a toxicology resource acts on.',
    'subdomains': 'Toxicology sub-domains that a resource serves, where no outside concept exists.',
    'maintained': 'Maintenance statuses of a resource, where no outside concept exists.',
    'hadRole': "FAIRsharing's labels for relations between records, and uses, the dataset's own, read subject first.",
}
# A date is stored under the property of what it refers to, its basis (DataCite's date types Issued, Accepted and
# Created, as crosswalked to schema.org and DCTERMS; publication and release, both Issued, are told apart by schema.org's
# date of first publication and DCAT's release date); a date of unrecorded basis is a dct:date. The sheet shows each
# date as First published with its Date basis.
DATE_FIELDS = {'publication': 'datePublished', 'release': 'dateReleased', 'adoption': 'dateAdopted',
               'FAIRsharing year': 'dateCreated', '': 'date'}


def concept(name, value):
    """The IRI of a value of the list `name`: its outside concept, else a term of ours. A relation label names its
    term (terms#implements); any other value's term is <list>-<value> (terms#phase-data-generation)."""
    if value in SAME.get(name, {}):
        return SAME[name][value]
    if name == 'hadRole':
        return TERMS + value
    return f"{TERMS}{name}-{re.sub('[^a-z0-9]+', '-', value.lower()).strip('-')}"


def _values(term, name, vocab, **entry):
    """A context entry whose stored values expand to their concepts (a JSON-LD 1.1 property-scoped context)."""
    return {'@id': term, '@type': '@vocab', **entry, '@context': {v: concept(name, v) for v in vocab}}


# Every field the graph holds has an entry. There is no @vocab, so the others stay out of the graph: derived fields
# (phase is the earliest phase of the span; principles follow from the FSR types), the curation fields, the sources
# and vocabularies, and the published FAIRsharing block (sources are linked through isBasedOn, terms by their IRIs).
CONTEXT = {
    '@version': 1.1,
    'schema': str(SCHEMA), 'dcat': 'http://www.w3.org/ns/dcat#', 'dct': 'http://purl.org/dc/terms/',
    'skos': 'http://www.w3.org/2004/02/skos/core#', 'rdf': 'http://www.w3.org/1999/02/22-rdf-syntax-ns#', 'fip': FIP,
    'prov': 'http://www.w3.org/ns/prov#', 'spdx': 'http://spdx.org/rdf/terms#',
    'identifier': {'@id': 'schema:identifier', '@type': '@id'},
    'name': 'schema:name', 'alternateName': {'@id': 'schema:alternateName', '@container': '@set'},
    'description': 'schema:description', 'url': 'schema:url',   # text, as CDIF requires
    'creator': 'schema:creator', 'version': 'schema:version', 'inLanguage': 'schema:inLanguage',
    'givenName': 'schema:givenName', 'familyName': 'schema:familyName', 'affiliation': 'schema:affiliation',
    'funding': 'schema:funding', 'funder': 'schema:funder',
    'dateModified': 'schema:dateModified', 'license': {'@id': 'schema:license', '@type': '@id'},
    'creditText': 'schema:creditText', 'isBasedOn': {'@id': 'schema:isBasedOn', '@type': '@id'},
    'wasDerivedFrom': {'@id': 'prov:wasDerivedFrom', '@type': '@id'},
    'keywords': {'@id': 'schema:keywords', '@container': '@set'},
    'parentOrganization': {'@id': 'schema:parentOrganization', '@type': '@id'},
    'temporalCoverage': 'schema:temporalCoverage',
    'variableMeasured': {'@id': 'schema:variableMeasured', '@container': '@set'},
    'propertyID': {'@id': 'schema:propertyID', '@type': '@id'}, 'value': 'schema:value',
    'distribution': {'@id': 'schema:distribution', '@container': '@set'},
    'contentUrl': 'schema:contentUrl', 'encodingFormat': 'schema:encodingFormat',
    'conformsTo': {'@id': 'dct:conformsTo', '@type': '@id'},
    'checksum': 'spdx:checksum', 'algorithm': 'spdx:algorithm',
    'checksumValue': 'spdx:checksumValue',
    'subjectOf': 'schema:subjectOf', 'maintainer': 'schema:maintainer', 'theme': {'@id': 'dcat:theme', '@type': '@id'},
    'resource': {'@id': 'dcat:resource', '@type': '@id', '@container': '@set'}, 'about': {'@id': 'schema:about', '@type': '@id'},   # the catalog record
    'additionalType': {'@id': 'schema:additionalType', '@type': '@id'}, 'sdDatePublished': 'schema:sdDatePublished',
    'hasPart': {'@id': 'schema:hasPart', '@container': '@set'},
    'schemaType': '@type', 'key': 'dct:identifier', 'fairsharingType': 'schema:additionalType',
    'fsrType': {'@id': 'rdf:type', '@type': '@id', '@container': '@set'},
    'origin': _values('schema:about', 'origin', ORIGIN),
    'subdomains': _values('schema:about', 'subdomains', SUBDOMAINS, **{'@container': '@set'}),
    'span': _values('dcat:theme', 'phase', PHASES, **{'@container': '@set'}),
    'qualifiedAttribution': {'@id': 'prov:qualifiedAttribution', '@container': '@set',   # derived from creatorType
                             '@context': {'hadRole': _values('dcat:hadRole', 'creatorType', STAKEHOLDER)}},
    'maintained': _values('schema:creativeWorkStatus', 'maintained', MAINTAINED),
    'datePublished': 'schema:datePublished', 'dateReleased': 'dct:issued', 'dateAdopted': 'dct:dateAccepted',
    'dateCreated': 'schema:dateCreated', 'date': 'dct:date',
    'dateSource': {'@id': 'schema:citation', '@type': '@id'},   # CDIF keeps subjectOf for the catalog record
    # ORCID or ROR links; schema.org has no contact point for a creative work
    'contactPoint': {'@id': 'dcat:contactPoint', '@type': '@id', '@container': '@set'},
    'fairsharingRecord': {'@id': 'schema:sameAs', '@type': '@vocab', '@context': {'@vocab': 'https://fairsharing.org/'}},
    'qualifiedRelation': {'@id': 'dcat:qualifiedRelation', '@container': '@set'},
    'relation': {'@id': 'dct:relation', '@type': '@id'},
    'hadRole': _values('dcat:hadRole', 'hadRole', RELATIONS),
    'fipDeclaration': {'@id': 'schema:hasPart', '@container': '@set'},
    'question': {'@id': 'fip:refers-to-question', '@type': '@id'}, 'considerations': 'fip:considerations',
    **{p: {'@id': 'fip:' + p, '@type': '@id'} for p in FIP_PROPERTIES},
    'fsr': {'@id': 'schema:sameAs', '@type': '@id', '@container': '@set'},
    'fsrNanopublication': {'@id': 'schema:mainEntityOfPage', '@type': '@id', '@container': '@set'},
}
# Links from a value's concept to outside concepts: (list, value, SKOS mapping property, outside concept). Some link
# an outside concept the dataset uses to another one, such as the IUPAC entry of a MeSH concept.
TERM_LINKS = [
    ('phase', 'Data generation', SKOS.closeMatch, T4FS + '0000108'),              # data production
    ('phase', 'Data generation', SKOS.closeMatch, EDAM + 'topic_3077'),           # data acquisition
    ('phase', 'Data integration', SKOS.closeMatch, T4FS + '0000487'),             # data integration
    ('phase', 'Data integration', SKOS.closeMatch, EDAM + 'topic_3366'),          # data integration and warehousing
    ('phase', 'Regulatory assessment', SKOS.relatedMatch, MESH + 'D018570'),      # risk assessment
    ('phase', 'Regulatory assessment', SKOS.relatedMatch, EDAM + 'topic_3394'),   # regulatory affairs
    ('phase', 'Regulatory assessment', SKOS.relatedMatch, T4FS + '0000507'),      # data quality
    ('phase', 'Regulatory assessment', SKOS.relatedMatch, IUPAC + '16194'),       # weight-of-evidence for toxicity
    ('phase', 'Regulatory assessment', SKOS.relatedMatch, VHP + 'VHP0000103'),    # safety assessment
    ('phase', 'Regulatory assessment', SKOS.relatedMatch, VHP + 'VHP0000159'),    # IATA
    ('phase', 'Regulatory assessment', SKOS.relatedMatch, VHP + 'VHP0000101'),    # risk assessment
    ('subdomains', 'conventional toxicology', SKOS.narrowMatch, WIKIDATA + 'Q6013136'),   # in vitro toxicology
    ('subdomains', 'conventional toxicology', DCTERMS.source, 'https://doi.org/10.1351/pac199365092003'),
    *[('subdomains', 'conventional toxicology', SKOS.broadMatch, o) for o in (NCIT_TOXICOLOGY, IUPAC + 'T06417')],
    ('subdomains', 'eco-toxicology', SKOS.exactMatch, IUPAC + '14399'),
    ('subdomains', 'toxicogenomics', SKOS.exactMatch, IUPAC + '16156'),
    ('creatorType', 'Regulator', SKOS.closeMatch, 'http://purl.obolibrary.org/obo/OBI_0000450'),   # regulatory agency
    ('maintained', 'active', SKOS.closeMatch,
     'http://publications.europa.eu/resource/authority/distribution-status/ONGOING'),
    ('hadRole', 'implements', SKOS.closeMatch, FIP + 'implements'),
    ('hadRole', 'implements', SKOS.closeMatch, 'http://semanticscience.org/resource/SIO_000233'),
    ('hadRole', 'implements', SKOS.closeMatch, DCTERMS.conformsTo),
    ('hadRole', 'profiles', SKOS.exactMatch, 'http://www.w3.org/ns/dx/prof/isProfileOf'),
    ('hadRole', 'profiles', SKOS.broadMatch, DCTERMS.conformsTo),
    ('hadRole', 'extends', SKOS.closeMatch, 'http://purl.org/spar/cito/extends'),
    ('hadRole', 'extends', SKOS.broadMatch, SCHEMA.isBasedOn),
    ('hadRole', 'deprecates', SKOS.closeMatch, DCTERMS.replaces),
    ('hadRole', 'related_to', SKOS.exactMatch, DCTERMS.relation),
    ('hadRole', 'recommends', SKOS.broadMatch, DCTERMS.relation),
    ('hadRole', 'uses', SKOS.broadMatch, DCTERMS.relation),
]


def term(field):
    """The term a field maps to, as the context writes it (schema:url); None for a field out of the graph."""
    entry = CONTEXT.get(field)
    return entry.get('@id') if isinstance(entry, dict) else entry


def iri(curie):
    """A compact IRI of the context (schema:url) in full."""
    prefix, _, local = curie.partition(':')
    return CONTEXT[prefix] + local


# Curated fields, in file order; edited in the Sheet. '@id', 'identifier', 'schemaType', 'buildsOnFair', 'fsrCategory',
# 'declaredIn' and 'principles' are derived, 'fsr' (a declared resource's IRIs in the FIPs) is imported; 'declared-by',
# 'fipDeclaration' and 'fsrNanopublication' exist only in the built site, 'fairsharing' only in the site, the sheet and
# the submission export.
CURATED = ['key', 'name', 'alternateName', 'decision', 'exclusionReason', 'coveredBy', 'fairsharingType', 'fsrType', 'origin',
           'phase', 'span', 'creatorType', 'subdomains', *DATE_FIELDS.values(), 'dateSource', 'creator', 'contactPoint',
           'url', 'description', 'maintained', 'manuscript', 'manuscriptEvidence', 'mentionedIn', 'fairsharingRecord',
           'fairsharingMatch', 'reviewedBy', 'note']
FIELD_ORDER = ['@id', 'identifier', 'schemaType'] + CURATED + ['buildsOnFair', 'fsrCategory', 'declaredIn', 'principles',
                                                               'qualifiedAttribution', 'fsr', 'qualifiedRelation',
                                                               'declared-by', 'fipDeclaration', 'fsrNanopublication',
                                                               'fairsharing']
RELATION_ORDER = ['relation', 'hadRole', 'evidence', 'source', 'reviewedBy', 'note']
LIST_FIELDS = {'alternateName', 'subdomains', 'creatorType', 'fsrType', 'span', 'mentionedIn', 'contactPoint'}
# Curated fields added after the Sheet went live count in the row fingerprint only once set: Row versions stay valid.
LATER = ('mentionedIn', 'contactPoint')
KEY_RE = re.compile(r'^[a-z0-9][a-z0-9_-]*$')
CONTACT_RE = re.compile(r'^https://(orcid\.org/\d{4}-\d{4}-\d{4}-\d{3}[\dX]|ror\.org/0[a-z0-9]{6}\d{2})$')
DATE_RE = re.compile(r'^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?$')
FS_CODE_RE = re.compile(r'FAIRsharing\.[A-Za-z0-9]+')


def new_document(resources=()):
    return {
        '@context': CONTEXT, '@id': BASE, '@type': 'schema:Dataset', 'identifier': DOI,
        'name': 'FAIR implementation ecosystem for toxicology',
        'description': 'Standards, databases, policies and tools used in toxicology, each typed as a FAIR-Enabling '
                       'Resource or another FAIR Supporting Resource, curated '
                       'by the ELIXIR Toxicology Community together with the FAIRsharing Toxicology collection, with '
                       'first publication dates, FAIRsharing types, lifecycle phases, sub-domains and relations.',
        'version': __version__, 'dateModified': '', 'inLanguage': 'en', 'license': LICENSE,
        'creator': {'@list': [*AUTHORS, CREATOR]}, 'funding': FUNDING,
        'keywords': KEYWORDS, 'creditText': FAIRSHARING_CREDIT, 'isBasedOn': [COLLECTION_DOI],
        'sources': {}, 'vocabularies': VOCABULARIES, 'hasPart': list(resources),
    }


# The dataset header that does not change between saves (normalise() keeps it current).
LICENSE = {'@id': 'https://creativecommons.org/licenses/by-sa/4.0/', '@type': 'schema:CreativeWork', 'name': 'CC BY-SA 4.0',
           'url': 'https://creativecommons.org/licenses/by-sa/4.0/'}
CREATOR = {'@type': 'schema:Organization', 'name': 'ELIXIR Toxicology Community',
           'url': 'https://elixir-europe.org/communities/toxicology',
           'parentOrganization': {'@id': 'https://ror.org/044rwnt51', '@type': 'schema:Organization', 'name': 'ELIXIR'}}
KEYWORDS = [{'@id': i, '@type': 'schema:DefinedTerm', 'name': n, 'identifier': i} for n, i in (
    ('Toxicology', NCIT_TOXICOLOGY), ('FAIR Supporting Resource', FSR),
    ('FAIR Implementation Profile', FIP + 'FAIR-Implementation-Profile'), ('Data management', EDAM + 'topic_3071'))]


def _org(name, ror=None):
    """A schema.org organisation, identified by its ROR ID when it has one."""
    return {**({'@id': 'https://ror.org/' + ror} if ror else {}), '@type': 'schema:Organization', 'name': name,
            **({'identifier': 'https://ror.org/' + ror} if ror else {})}


# The authors' affiliations, named as in the paper, with their ROR IDs (DNTOX GmbH has none).
ORGS = {'rivm': _org('National Institute for Public Health and the Environment (RIVM)', '01cesdt21'),
        'um': _org('Maastricht University', '02jz4aj89'), 'bham': _org('University of Birmingham', '03angcq70'),
        'leiden': _org('Leiden University', '027bh9e22'), 'gff': _org('GO FAIR Foundation', '056j50v04'),
        'dntox': _org('DNTOX GmbH'), 'iuf': _org('Leibniz Institute of Environmental Medicine (IUF)', '0163xqp73'),
        'bfr': _org('German Federal Institute for Risk Assessment (BfR)', '03k3ky186'),
        'uu': _org('Utrecht University', '04pp8hn57'), 'upc': _org('Université Paris Cité', '05f82e368'),
        'hu': _org('HU University of Applied Sciences Utrecht', '028z9kw20'), 'tno': _org('TNO', '01bnjb948'),
        'herts': _org('University of Hertfordshire', '0267vjk41')}
# The authors in the order of the paper, with their ORCID iDs; CITATION.cff lists the same people in the same order.
AUTHORS = [{'@id': 'https://orcid.org/' + orcid, '@type': 'schema:Person', 'name': f'{given} {family}',
            'givenName': given, 'familyName': family, 'identifier': 'https://orcid.org/' + orcid,
            'affiliation': [ORGS[a] for a in affiliations.split()]}
           for given, family, orcid, affiliations in (
               ('Jente', 'Houweling', '0009-0005-3680-0645', 'rivm um'),
               ('Indrani', 'Mahapatra', '0000-0002-6396-0848', 'bham'),
               ('Gerhard', 'Burger', '0000-0003-1062-5576', 'leiden gff'),
               ('Arif', 'Dönmez', '0000-0003-3828-7724', 'dntox iuf'),
               ('Danyel', 'Jennen', '0000-0002-8618-2487', 'um'),
               ('Saurav', 'Kumar', '0000-0003-0593-2598', 'bfr'),
               ('Vikas', 'Kumar', '0000-0002-9795-5967', 'bfr'),
               ('Anne', 'Kienhuis', '0000-0002-6465-4498', 'rivm uu'),
               ('Giulia', 'Callegaro', '0000-0002-7627-7271', 'leiden'),
               ('Karine', 'Audouze', '0000-0001-7525-4089', 'upc'),
               ('Marc', 'Teunis', '0000-0002-3496-6669', 'hu'),
               ('Rob', 'Stierum', '0000-0002-4409-1974', 'tno'),
               ('Iseult', 'Lynch', '0000-0003-4250-4584', 'bham'),
               ('Chris', 'Evelo', '0000-0002-5301-3142', 'um'),
               ('Marvin', 'Martens', '0000-0003-2230-0840', 'um'),
               ('Egon', 'Willighagen', '0000-0001-7542-0286', 'um'),
               ('Sara', 'Morsy', '0000-0002-2477-1139', 'herts'))]
# The grants behind the dataset, its dashboard and the paper: an identifier that is not a link stays text.
FUNDING = [{'@type': 'schema:MonetaryGrant', 'name': name,
            'identifier': grant if grant.startswith('https://') else {'@value': grant}, 'funder': funder}
           for name, grant, funder in (
               ('Virtual Human Platform for Safety Assessment (VHP4Safety)', 'NWA.1292.19.272',
                _org('Dutch Research Council (NWO)', '04jsz6e67')),
               ('ELIXIR implementation study INTOXICOM', 'NL-2023-INTOXICOM', _org('ELIXIR', '044rwnt51')),
               ('European Partnership for the Assessment of Risks from Chemicals',
                'https://doi.org/10.3030/101057014', _org('European Commission', '00k4n6c32')),
               ('Horizon Europe Guarantee Fund', '10045979',
                _org('Innovate UK', '05ar5fy68')))]
HEADER = ('identifier', 'description', 'inLanguage', 'license', 'creator', 'funding', 'keywords')


def citation_authors():
    """The authors as Zenodo cites the dataset: each by family name and initials, the last after an ampersand."""
    names = [f"{a['familyName']}, {' '.join(p[0] + '.' for p in a['givenName'].split())}" for a in AUTHORS]
    return ', '.join([*names[:-1], '& ' + names[-1]]) if names[1:] else names[0]


def vocabulary(doc):
    """Our terms as RDF, for terms.ttl and terms.jsonld: each list in TERM_SETS as a schema:DefinedTermSet and
    skos:ConceptScheme <list>-values, with a term (schema:DefinedTerm and skos:Concept, named by concept()) for each
    value that has no outside concept. Its name is the stored value; its definition comes from the document."""
    t, head = rdflib.Namespace(TERMS), URIRef(TERMS[:-1])
    g = rdflib.Graph(bind_namespaces='none')
    for prefix, ns in (('terms', TERMS), ('fip', FIP), ('schema', SCHEMA), ('dct', DCTERMS), ('skos', SKOS),
                       ('rdf', RDF), ('rdfs', RDFS), ('owl', OWL)):
        g.bind(prefix, ns)
    g += [(head, RDF.type, OWL.Ontology), (head, RDFS.label, Literal(f"Terms of the {doc['name']}")),
          (head, OWL.versionInfo, Literal(doc['version'])), (head, DCTERMS.license, URIRef(LICENSE['@id']))]
    for name, about in TERM_SETS.items():           # each a concept scheme of the CDIF Concept Scheme profile
        s = t[name + '-values']
        g += [(s, RDF.type, SCHEMA.DefinedTermSet), (s, RDF.type, SKOS.ConceptScheme), (s, SCHEMA.name, Literal(name + ' values')),
              (s, SKOS.prefLabel, Literal(name + ' values')), (s, SKOS.definition, Literal(about)),
              (s, DCTERMS.conformsTo, URIRef('https://w3id.org/cdif/conceptscheme/1.1'))]
        for value, definition in doc['vocabularies'][name].items():
            if value not in SAME.get(name, {}):
                c = URIRef(concept(name, value))
                g += [(c, RDF.type, SCHEMA.DefinedTerm), (c, RDF.type, SKOS.Concept), (c, SCHEMA.name, Literal(value)),
                      (c, SKOS.prefLabel, Literal(value)), (c, SCHEMA.description, Literal(definition)),
                      (c, SKOS.definition, Literal(definition)), (c, SCHEMA.termCode, Literal(c[len(TERMS):])),
                      (c, SCHEMA.inDefinedTermSet, s), (c, SKOS.inScheme, s), (s, SKOS.hasTopConcept, c)]
    g += [(URIRef(concept(name, value)), p, URIRef(o)) for name, value, p, o in TERM_LINKS]
    return g


# ---- derived values --------------------------------------------------------------------------------------------------

def lane(r):
    """Dashboard lane by phase (display only, never stored): generic and life-science resources have
    their own lanes; a toxicology resource sits in the lane of its phase."""
    if r.get('origin') == 'Generic':
        return 'Generic infrastructure'
    if r.get('origin') == 'Life Sciences':
        return 'Life sciences infrastructure'
    return LANE_OF_PHASE.get(r.get('phase'), '')


def in_figure(r):
    """Whether the figure draws a resource, as the dashboard does: included, dated and in a lane, not a FAIR
    Implementation Community, and not one whose sub-domains are all outside the manuscript's scope."""
    sub = set(r.get('subdomains', []))
    return (r.get('decision') == 'include' and FIC not in r.get('fsrType', []) and bool(_year(r)) and bool(lane(r))
            and not (sub and sub <= set(OUTSIDE_MANUSCRIPT_SCOPE)))


def creator_lane(r):
    """Dashboard lane by creator: the toxicology lanes follow the creator types, 'Made jointly' for several."""
    if r.get('origin') != 'Toxicology':
        return lane(r)
    types = r.get('creatorType') or []
    if len(types) > 1:
        return 'Made jointly'
    return CREATOR_LANE_OF.get(types[0], '') if types else ''


def registry(r):
    t = TYPES.get(r.get('fairsharingType'))
    return t[0] if t else None


@functools.cache
def fip_ontology():
    """The FIP ontology as a graph: from the local cache, read from its IRI first when the cache has none."""
    if not os.path.exists(FIP_ONTOLOGY):
        text = web.get(FIP, 'text/turtle')
        os.makedirs(os.path.dirname(FIP_ONTOLOGY), exist_ok=True)
        with open(FIP_ONTOLOGY, 'w', encoding='utf-8') as f:
            f.write(text)
    return rdflib.Graph().parse(FIP_ONTOLOGY, format='turtle')


def fip_ontology_version_iri():
    """The IRI of the ontology version read, such as https://w3id.org/fair/fip/terms/FIP-Ontology_20260227."""
    return str(fip_ontology().value(None, DCTERMS.isVersionOf, URIRef(FIP + 'FIP-Ontology')))


def fip_ontology_version():
    return str(fip_ontology().value(URIRef(fip_ontology_version_iri()), RDFS.label))


@functools.cache
def fsr_types():
    """Every class under FAIR Supporting Resource in the FIP ontology: IRI -> (label, direct FSR subclass, FER).
    FAIR-Enabling Resource does not count as a direct FSR subclass here: an FER type keeps its other one, such as
    FAIR specification."""
    sub, fsr, fer = rdflib.RDFS.subClassOf, rdflib.URIRef(FSR), rdflib.URIRef(FER)
    g, out = fip_ontology(), {}
    direct = set(g.subjects(sub, fsr)) - {fer}
    for c in set(g.transitive_subjects(sub, fsr)) - {fsr}:
        up = set(g.transitive_objects(c, sub)) - {c}
        label = min(map(str, g.objects(c, rdflib.RDFS.label)), key=lambda s: (sum(map(str.isupper, s)), s),
                    default='None')                    # of several labels, the sentence-case one: the fewest capitals
        out[str(c)] = (label, str(next(iter(up & direct), c)), c == fer or fer in up)
    return out


@functools.cache
def fsr_offered():
    """The FSR types offered: the FSR typology as the ontology draws it, the classes under a TYPOLOGY class and one
    level below that are not deprecated, and FAIR Implementation Community."""
    g, sub = fip_ontology(), rdflib.RDFS.subClassOf
    gone = set(g.subjects(rdflib.RDF.type, rdflib.OWL.DeprecatedClass))
    first = {c for b in TYPOLOGY for c in g.subjects(sub, URIRef(b))} - gone
    second = {c for m in first for c in g.subjects(sub, m)} - gone
    return sorted({str(c) for c in first | second} | {FIC})


# The FAIR principles a FAIR-enabling resource can enable, by group, as the FIP ontology names them.
PRINCIPLES = {'Findable': ['F1', 'F2', 'F3', 'F4'], 'Accessible': ['A1.1', 'A1.2', 'A2'],
              'Interoperable': ['I1', 'I2', 'I3'], 'Reusable': ['R1.1', 'R1.2', 'R1.3']}
PRINCIPLE_ORDER = [p for group in PRINCIPLES.values() for p in group]


@functools.cache
def enables():
    """FER type IRI -> (the principles it enables in the FIP ontology, inherited from its superclasses too; the
    principles it states itself)."""
    g, prop, base = fip_ontology(), URIRef(FIP + 'enables'), 'https://w3id.org/fair/principles/terms/'
    own = lambda c: frozenset(str(p)[len(base):] for p in g.objects(URIRef(c), prop))
    return {t: (frozenset().union(*map(own, g.transitive_objects(URIRef(t), RDFS.subClassOf))), own(t))
            for t, (_, _, fer) in fsr_types().items() if fer}


def principle_names():
    """Principle -> the names of the FER types that enable that principle alone, by which the figures name it."""
    return {p: sorted(fsr_types()[t][0] for t, (_, own) in enables().items() if own == {p}) for p in PRINCIPLE_ORDER}


def fs_ref(value):
    """Normalise a FAIRsharing reference (DOI, URL, code, numeric id or legacy bsg- id) to 'FAIRsharing.xxx', a numeric
    string or 'bsg-xxx'."""
    value = str(value or '').strip()
    m = FS_CODE_RE.search(value)
    if m:
        return m.group(0)
    m = re.fullmatch(r'(?:https?://(?:www\.)?fairsharing\.org/(?:fairsharing_records/)?)?(\d+|bsg-[a-z]?\d+)/?', value)
    return m.group(1) if m else value


def slug(text, taken=()):
    """A new key from a name or abbreviation, unique among `taken`."""
    words = [w for w in re.split(r'[^a-z0-9]+', str(text).lower()) if w]
    base = ''
    for w in words:                                   # whole words only, at most 16 characters
        if base and len(base) + 1 + len(w) > 16:
            break
        base = f'{base}_{w}' if base else w[:16]
    base = base or 'resource'
    key, n = base, 2
    while key in taken:
        key, n = f'{base}_{n}', n + 1
    return key


def iri_of(r):
    if FIC in r.get('fsrType', []) and NANOPUB_RE.match(r.get('@id') or ''):
        return r['@id']                                     # a FIC is identified by its FIC nanopublication
    code = fs_ref(r.get('fairsharingRecord'))
    if r.get('fairsharingMatch') == 'confirmed' and code.startswith('FAIRsharing.'):
        return 'https://doi.org/10.25504/' + code
    return BASE + '#' + r['key']


def normalise(doc):
    """Derive @id, buildsOnFair and the FSR and FIP fields, order fields, sort resources and relations, keep relation
    targets in step with @ids."""
    old_ids = {r.get('@id'): r['key'] for r in doc['hasPart']}
    for r in doc['hasPart']:
        for f in CURATED:                                   # no stray spaces in curated text
            if isinstance(r.get(f), str):
                r[f] = r[f].strip()
            elif isinstance(r.get(f), list):
                r[f] = [x.strip() if isinstance(x, str) else x for x in r[f]]
        for f, vocab in (('subdomains', SUBDOMAINS), ('creatorType', STAKEHOLDER), ('span', PHASES),
                         ('mentionedIn', ETC_DOCUMENTS), ('fsrType', fsr_offered())):
            if r.get(f):                                    # one canonical order, so round trips are exact
                known = [x for x in vocab if x in r[f]]
                r[f] = known + [x for x in r[f] if x not in vocab]
        if r.get('fairsharingRecord'):
            r['fairsharingRecord'] = fs_ref(r['fairsharingRecord'])
        if 'dateBasis' in r and (r['dateBasis'] or '') in DATE_FIELDS:   # a date as the sheet and the imports give
            date, basis = r.pop('datePublished', ''), r.pop('dateBasis') or ''   # it: first published, date basis
            for f in DATE_FIELDS.values():
                r.pop(f, None)
            if date:
                r[DATE_FIELDS[basis]] = date
        r['@id'] = iri_of(r)
        r['identifier'] = r['@id']
        r['schemaType'] = 'schema:SoftwareApplication' if r.get('fairsharingType') == 'Tool' else 'schema:CreativeWork'
    new_ids = {r['key']: r['@id'] for r in doc['hasPart']}
    target = lambda v: new_ids.get(old_ids.get(v, v.removeprefix(BASE).lstrip('#')), v)   # an @id, or #key
    declared = {}                                           # target @id -> [(FIP @id, principle)]
    for r in doc['hasPart']:
        for q in r.get('qualifiedRelation', []):
            q['relation'] = target(q['relation'])
        for d in r.get('fipDeclaration', []):
            for p in FIP_PROPERTIES.keys() & d.keys():
                declared.setdefault(d[p], []).append((r['@id'], d.get('principle')))
    by_id = {r['@id']: r for r in doc['hasPart']}
    for r in doc['hasPart']:                                # derived: a toxicology resource building on FAIR
        fair = r.get('origin') == 'Toxicology' and (_year(r) or 0) >= FAIR_PUBLISHED and any(
            q.get('hadRole') in BUILDS_ON and (by_id.get(q['relation']) or {}).get('origin') == 'Generic'
            for q in r.get('qualifiedRelation', []))
        if fair:
            r['buildsOnFair'] = True
        else:
            r.pop('buildsOnFair', None)
        types = [fsr_types()[t] for t in r.get('fsrType', []) if t in fsr_types()]
        r['fsrCategory'] = (FER if any(t[2] for t in types) else FSR) if types else ''   # an FER when one type is
        r['qualifiedAttribution'] = [{'@type': 'prov:Attribution', 'hadRole': t} for t in r.get('creatorType', [])]
        r['declaredIn'] = sorted({fip for fip, _ in declared.get(r['@id'], [])})
        r['principles'] = sorted({p for t in r.get('fsrType', []) for p in enables().get(t, ((), ()))[0]},
                                 key=lambda p: (PRINCIPLE_ORDER.index(p) if p in PRINCIPLE_ORDER else len(PRINCIPLE_ORDER), p))
    doc['hasPart'] = sorted((_ordered(r) for r in doc['hasPart']), key=lambda r: r['key'])
    doc['@context'] = CONTEXT
    doc['@id'] = BASE
    doc['vocabularies'] = VOCABULARIES
    doc['version'] = __version__
    doc.update({k: new_document()[k] for k in HEADER})
    return doc


def _ordered(r):
    out = {k: r[k] for k in FIELD_ORDER if r.get(k) not in (None, '', [], {})}
    out.update({k: v for k, v in r.items() if k not in out and v not in (None, '', [], {})})
    if 'qualifiedRelation' in out:
        rels = [{k: q[k] for k in RELATION_ORDER if q.get(k) not in (None, '')} for q in out['qualifiedRelation']]
        out['qualifiedRelation'] = sorted(rels, key=lambda q: (q['relation'].removeprefix(BASE), q['hadRole']))   # own
        # targets first, as when their @ids were relative, so the sheet keeps its row order
    return out


# ---- validation ------------------------------------------------------------------------------------------------------

def check(doc):
    """Return (errors, warnings). Errors block a save; warnings fail only `fairtox validate --strict`."""
    errors, warnings = [], []
    if fip_ontology_version() != FIP_ONTOLOGY_VERSION:
        warnings.append(f'the FIP ontology is now {fip_ontology_version()!r}; the types were checked against '
                        f'{FIP_ONTOLOGY_VERSION!r}')
    rs = doc.get('hasPart', [])
    keys = [r.get('key') for r in rs]
    by_key = {r.get('key'): r for r in rs}
    by_id = {r.get('@id'): r for r in rs}
    for k in {k for k in keys if keys.count(k) > 1}:
        errors.append(f'{k}: duplicate key')
    ids = [r.get('@id') for r in rs]
    for k in {r.get('key') for r in rs if ids.count(r.get('@id')) > 1}:
        errors.append(f'{k}: has the same identifier as another row')
    today = dt.date.today()
    for r in rs:
        k = r.get('key')
        e = errors.append
        if not isinstance(k, str) or not KEY_RE.match(k):
            e(f'{k!r}: key must be lowercase letters, digits, _ or -')
            continue
        if not r.get('name'):
            e(f'{k}: name is empty')
        for field, vocab in (('decision', DECISION), ('fairsharingType', TYPES), ('origin', ORIGIN), ('phase', PHASES),
                             ('dateBasis', DATE_BASIS), ('maintained', MAINTAINED), ('manuscript', MANUSCRIPT),
                             ('fairsharingMatch', MATCH), ('exclusionReason', EXCLUSION)):
            if r.get(field) not in (None, '') and r[field] not in vocab:
                e(f'{k}: {field} {r[field]!r} is not an allowed value')
        if r.get('decision') not in DECISION:
            e(f'{k}: decision is required')
        if (r.get('decision') == 'exclude') != bool(r.get('exclusionReason')):
            e(f'{k}: an exclusion reason is required exactly when the decision is exclude')
        if r.get('exclusionReason') == 'E6' and r.get('coveredBy') not in by_key:
            e(f'{k}: exclusion reason E6 needs Covered by naming another row')
        if r.get('coveredBy') and (r['coveredBy'] not in by_key or r['coveredBy'] == k):
            e(f'{k}: covered by {r["coveredBy"]!r} is not another row')
        if r.get('decision') != 'exclude' and FIC not in r.get('fsrType', []):   # excluded rows and communities
            if (r.get('origin') == 'Toxicology') != bool(r.get('phase')):            # are not plotted
                e(f'{k}: a phase is required exactly when the origin is Toxicology')
            if (r.get('origin') == 'Toxicology') != bool(r.get('creatorType')):
                e(f'{k}: at least one creator type is required exactly when the origin is Toxicology')
        for s in r.get('creatorType', []) if isinstance(r.get('creatorType'), list) else []:
            if s not in STAKEHOLDER:
                e(f'{k}: creator type {s!r} is not an allowed value')
        for d in r.get('mentionedIn', []):
            if d not in ETC_DOCUMENTS:
                e(f'{k}: community document {d!r} is not an allowed value')
        for c in r.get('contactPoint', []):
            if not CONTACT_RE.match(c):
                e(f'{k}: contact {c!r} must be an ORCID or ROR link')
        for s in r.get('subdomains', []):
            if s not in SUBDOMAINS:
                e(f'{k}: sub-domain {s!r} is not an allowed value')
        span = r.get('span') or []
        for s in span:
            if s not in PHASES:
                e(f'{k}: span {s!r} is not a phase')
        if (span or r.get('phase')) and next((p for p in PHASES if p in span), None) != r.get('phase'):
            e(f'{k}: the span must contain the phase as its earliest phase')
        types = r.get('fsrType') or []
        for t in types:
            if t not in fsr_offered():
                e(f'{k}: FSR type {t!r} is not an allowed value')
        if FIC in types and len(types) > 1:
            e(f'{k}: a FAIR Implementation Community has no other FSR type')
        if FIC in types and not NANOPUB_RE.match(r.get('@id') or ''):
            e(f'{k}: FAIR Implementation Community needs its FIC nanopublication as @id')
        for field in LIST_FIELDS:
            if not isinstance(r.get(field, []), list):
                e(f'{k}: {field} must be a list')
        dates = [f for f in DATE_FIELDS.values() if r.get(f)]
        if len(dates) > 1:
            e(f'{k}: one date only, under the field of its basis, not {", ".join(dates)}')
        d = first_date(r)[0]
        if d:
            m = DATE_RE.match(str(d))
            try:
                ok = bool(m) and 1900 <= int(m.group(1)) <= today.year and \
                    dt.date(int(m.group(1)), int(m.group(2) or 1), int(m.group(3) or 1)) <= today
            except ValueError:
                ok = False
            if not ok:
                e(f'{k}: first published {d!r} must be YYYY, YYYY-MM or YYYY-MM-DD and not in the future')
        for field in ('url', 'dateSource'):
            if r.get(field) and not re.match(r'^https?://\S+$', r[field]):
                e(f'{k}: {field} {r[field]!r} must be an http(s) URL')
        seen = set()
        for q in r.get('qualifiedRelation', []):
            t = by_id.get(q.get('relation'))
            role = q.get('hadRole')
            if t is None:
                e(f'{k}: relation target {q.get("relation")!r} is not in the dataset')
                continue
            if t is r:
                e(f'{k}: relation to itself')
            if role not in RELATIONS:
                e(f'{k}: relation {role!r} is not an allowed label')
            if q.get('evidence') not in EVIDENCE:
                e(f'{k}: relation evidence {q.get("evidence")!r} is not an allowed value')
            if (t['key'], role) in seen:
                e(f'{k}: duplicate relation {role} {t["key"]}')
            seen.add((t['key'], role))
            if role in RELATIONS and RELATIONS[role][1] and q.get('evidence') != 'FAIRsharing' and \
                    _year(r) and _year(t) and _year(r) < _year(t):
                warnings.append(f'{k}: {role} {t["key"]} points to a resource first published later')
            if role in RELATIONS and not possible(role, r, t):
                warnings.append(f'{k}: {role} {t["key"]} is not possible between these kinds of resource')
        if r.get('decision') == 'include':
            missing = (['first published'] if not first_date(r)[0] else []) + \
                [f for f in ('dateSource', 'url', 'fairsharingType', 'fsrType', 'origin') if not r.get(f)]
            if r.get('fairsharingMatch') != 'confirmed' and not r.get('description'):
                missing.append('description')
            if missing:
                warnings.append(f'{k}: included but missing {", ".join(missing)}')
            if r.get('fairsharingMatch') == 'to check':
                warnings.append(f'{k}: FAIRsharing match still to check')
    return errors, warnings


def possible(role, r, t):
    """Whether a relation may hold: FAIRsharing allows its label between the two registries, a Tool or a Collection
    also counting as the registry of each of its FSR columns; implements also from a FAIR-Enabling Resource to a FAIR
    specification (fip:implements). Not checked while an end lacks the type this needs; a label of the dataset's own
    is not constrained."""
    if role not in ALLOWED:
        return True
    fsr = lambda x: [fsr_types()[i] for i in x.get('fsrType', []) if i in fsr_types()]

    def regs(x):
        own, cols = registry(x), {COLUMN_REGISTRY.get(f[1]) for f in fsr(x)}
        return ({own} | cols if own in ('Tool', 'Collection') else {own}) - {None, 'Tool'}
    a, b = regs(r), regs(t)
    if not (a and b) or any((x, y) in ALLOWED.get(role, ()) for x in a for y in b):
        return True
    return role == 'implements' and any(s[2] for s in fsr(r)) and \
        any(o[1] == FIP + 'FAIR-Specification' for o in fsr(t))


def first_date(r):
    """(date, basis): when the resource first became public, and what that date refers to; ('', '') when unknown."""
    return next(((r[f], basis) for basis, f in DATE_FIELDS.items() if r.get(f)), ('', ''))


def _year(r):
    m = DATE_RE.match(str(first_date(r)[0]))
    return int(m.group(1)) if m else None


# ---- load, save, change log ------------------------------------------------------------------------------------------

def load(path=DATASET):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def dumps(doc):
    return json.dumps(doc, indent=1, ensure_ascii=False) + '\n'


def _stable(doc):
    """The document without dateModified, to decide whether a save changes anything."""
    d = copy.deepcopy(doc)
    d.pop('dateModified', None)
    return d


def save(doc, path=DATASET):
    """Normalise, validate and write atomically. Returns False when nothing but timestamps would change."""
    doc = normalise(doc)
    errors, _ = check(doc)
    if errors:
        raise ValueError('dataset not saved:\n  ' + '\n  '.join(errors))
    if os.path.exists(path) and _stable(load(path)) == _stable(doc):
        return False
    doc['dateModified'] = dt.date.today().isoformat()
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=folder, suffix='.tmp')
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        f.write(dumps(doc))
    os.replace(tmp, path)
    return True


def row_hash(r):
    """Short fingerprint of a resource's curated fields. The Sheet carries it per row, so ingest can refuse an edit
    to a row that changed in the dataset after the Sheet was built, while rows nobody touched merge cleanly."""
    fields = [r.get(k) for k in CURATED if k not in LATER] + [[k, r[k]] for k in LATER if r.get(k)]
    return hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()[:10]


def relation_hash(x):
    """Short fingerprint of a relation row (relation_rows): the Sheet carries it per line, like a row's version."""
    fields = [x[k] for k in ('subject', 'hadRole', 'target', 'evidence', 'source', 'reviewedBy', 'note')]
    return hashlib.sha256(json.dumps(fields).encode()).hexdigest()[:10]


def relation_of(field, old, new):
    """The label and target that a change-log line about a relation names: field 'relation' adds or removes one
    ('label target' as new or old), 'relation label target field' changes one of its fields."""
    return tuple((old if new == '(removed)' else new).split()[:2] if field == 'relation' else field.split()[1:3])


def relation_rows(doc):
    """Relations as flat rows: subject key, label, target key, evidence, source, reviewedBy, note."""
    key_of = {r['@id']: r['key'] for r in doc['hasPart']}
    return [{'subject': r['key'], 'hadRole': q['hadRole'], 'target': key_of.get(q['relation'], q['relation']),
             'evidence': q.get('evidence', ''), 'source': q.get('source', ''), 'reviewedBy': q.get('reviewedBy', ''),
             'note': q.get('note', '')}
            for r in doc['hasPart'] for q in r.get('qualifiedRelation', [])]


def set_relation(doc, subject, role, target, keep=True, **fields):
    """Add the relation from subject to target, change the one there is, or with keep False drop it: the one place where
    the sheet, the editor and any import change a relation. Each field given (evidence, source, reviewedBy, note)
    replaces its value and the others stay; an empty evidence keeps the one there is, else curator. A change to a
    confirmed relation that comes without initials empties its Reviewed by, so that a curator confirms it again.
    Returns the relation, or None when it went."""
    rows = {r['key']: r for r in doc['hasPart']}
    rels, to = rows[subject].setdefault('qualifiedRelation', []), rows[target]['@id']
    q = next((x for x in rels if (x['relation'], x['hadRole']) == (to, role)), None)
    if not keep:
        if q is not None:
            rels.remove(q)
        return None
    if q is None:
        q = {'relation': to, 'hadRole': role}
        rels.append(q)
    fields['evidence'] = fields.get('evidence') or q.get('evidence') or 'curator'
    if q.get('reviewedBy') and 'reviewedBy' not in fields and any(q.get(k, '') != v for k, v in fields.items()):
        fields['reviewedBy'] = ''
    q.update(fields)
    return q


def diff(old, new):
    """Field-level differences in curated fields and relations: (key, field, old, new)."""
    out = []
    a = {r['key']: r for r in old['hasPart']}
    b = {r['key']: r for r in new['hasPart']}
    for k in sorted(a.keys() - b.keys()):
        out.append((k, '(row)', a[k].get('name', ''), '(removed)'))
    for k in sorted(b.keys() - a.keys()):
        out.append((k, '(row)', '(new)', b[k].get('name', '')))
    for k in sorted(a.keys() & b.keys()):
        for f in CURATED[1:]:
            x, y = _text(a[k].get(f)), _text(b[k].get(f))
            if x != y:
                out.append((k, f, x, y))
    ra = {(x['subject'], x['hadRole'], x['target']): x for x in relation_rows(old)}
    rb = {(x['subject'], x['hadRole'], x['target']): x for x in relation_rows(new)}
    for t in sorted(ra.keys() - rb.keys()):
        out.append((t[0], 'relation', f'{t[1]} {t[2]}', '(removed)'))
    for t in sorted(rb.keys() - ra.keys()):
        out.append((t[0], 'relation', '(new)', f'{t[1]} {t[2]}'))
    for t in sorted(ra.keys() & rb.keys()):
        for f in ('evidence', 'source', 'reviewedBy', 'note'):
            if ra[t][f] != rb[t][f]:
                out.append((t[0], f'relation {t[1]} {t[2]} {f}', ra[t][f], rb[t][f]))
    return out


def _text(v):
    return '; '.join(v) if isinstance(v, list) else ('' if v is None else str(v))


def log_changes(changes, round_name, source, by=None, path=CHANGES):
    """Append (key, field, old, new) rows to the change log, each with a new UUID; `by` maps key -> curator initials.
    A change with a fifth item, such as a relation read back with its own Reviewed by, is logged under that name."""
    if not changes:
        return
    new = not os.path.exists(path)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    today = dt.date.today().isoformat()
    with open(path, 'a', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        if new:
            w.writerow(['id', 'date', 'round', 'key', 'field', 'old', 'new', 'by', 'source'])
        for key, field, old, new_value, *who in changes:
            w.writerow([uuid.uuid4(), today, round_name, key, field, old, new_value,
                        who[0] if who else (by or {}).get(key, ''), source])
