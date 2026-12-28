from typing import Tuple

from verbecc.core.defs.types.lang_code import LangCodeISO639_1
from verbecc.core.defs.types.participle_inflection import ParticipleInflection
from verbecc.core.defs.types.person import Person
from verbecc.core.defs.types.number import Number

# placeholder used in instances where no value is available
NO_VALUE = "-"

# map of ISO 639-1 codes to long names (in target language)
SUPPORTED_LANGUAGES: dict[LangCodeISO639_1, str] = {
    LangCodeISO639_1.ca: "català",
    LangCodeISO639_1.es: "español",
    LangCodeISO639_1.fr: "français",
    LangCodeISO639_1.it: "italiano",
    LangCodeISO639_1.pt: "português",
    LangCodeISO639_1.ro: "română",
}

# Order of grammatical persons in data structures
# for most moods and tenses
# Exceptions: imperative and participle
# Note: 'usted' is grammatically 3s despite being semantically 2s
# Note: 'ustedes' is grammatically 3p despite being semantically 2p
PERSONS: tuple[Tuple[Person, Number], ...] = (
    (Person.First, Number.Singular),
    (Person.Second, Number.Singular),
    (Person.Third, Number.Singular),
    (Person.First, Number.Plural),
    (Person.Second, Number.Plural),
    (Person.Third, Number.Plural),
)

# e.g. manger : mange, mangeons, mangez
IMPERATIVE_PERSONS_FR: tuple[Tuple[Person, Number], ...] = (
    (Person.Second, Number.Singular),
    (Person.First, Number.Plural),
    (Person.Second, Number.Plural),
)

# e.g. habla, hable, hablemos, hablad, hablen
IMPERATIVE_PERSONS_ES: tuple[Tuple[Person, Number], ...] = (
    (Person.Second, Number.Singular),
    (Person.Third, Number.Singular),
    (Person.First, Number.Plural),
    (Person.Second, Number.Plural),
    (Person.Third, Number.Plural),
)

# e.g. habla, habli, hablem, hableu, hablin
IMPERATIVE_PERSONS_CA = IMPERATIVE_PERSONS_ES

# e.g. -, sii, sia, siamo, siate, siano
# Italian currently has the "-" (NO_VALUE) placeholder for the 1s unlike French and Spanish
# TODO: Make them consistent
IMPERATIVE_PERSONS_IT: tuple[Tuple[Person, Number], ...] = (
    (Person.First, Number.Singular),
    (Person.Second, Number.Singular),
    (Person.Third, Number.Singular),
    (Person.First, Number.Plural),
    (Person.Second, Number.Plural),
    (Person.Third, Number.Plural),
)

# e.g. -, sê tu, seja você, sejamos nós, sede vós, sejam vocês
# Portuguese currently has the "-" placeholder for the 1s like Italian and unlike French and Spanish
# TODO: Make them consistent
IMPERATIVE_PERSONS_PT = IMPERATIVE_PERSONS_IT

# The Romanian imperative is used for commands and requests and
# is formed primarily using the second person verb forms.
IMPERATIVE_PERSONS_RO: tuple[Tuple[Person, Number], ...] = (
    (Person.Second, Number.Singular),
    (Person.Second, Number.Plural),
)

IMPERATIVE_PERSONS: dict[LangCodeISO639_1, tuple[Tuple[Person, Number], ...]] = {
    LangCodeISO639_1.fr: IMPERATIVE_PERSONS_FR,
    LangCodeISO639_1.es: IMPERATIVE_PERSONS_ES,
    LangCodeISO639_1.ca: IMPERATIVE_PERSONS_CA,
    LangCodeISO639_1.it: IMPERATIVE_PERSONS_IT,
    LangCodeISO639_1.pt: IMPERATIVE_PERSONS_PT,
    LangCodeISO639_1.ro: IMPERATIVE_PERSONS_RO,
}

# Default order of participle inflections in XML
# Currently overridden by some langs because the XML
# templates are inconsistent (TODO: Standardize the XML files)
# Default order is like French XML file, i.e. MS, MP, FS, FP
# But in some lang XML files, e.g. Italian, the order is MS, FS, MP, FP,
PARTICIPLE_INFLECTIONS_DEFAULT: tuple[ParticipleInflection, ...] = (
    ParticipleInflection.MasculineSingular,
    ParticipleInflection.MasculinePlural,
    ParticipleInflection.FeminineSingular,
    ParticipleInflection.FemininePlural,
)

PARTICIPLE_INFLECTION_FR = PARTICIPLE_INFLECTIONS_DEFAULT
PARTICIPLE_INFLECTION_ES = PARTICIPLE_INFLECTIONS_DEFAULT
PARTICIPLE_INFLECTION_PT = PARTICIPLE_INFLECTIONS_DEFAULT
PARTICIPLE_INFLECTION_CA = PARTICIPLE_INFLECTIONS_DEFAULT
PARTICIPLE_INFLECTION_RO = PARTICIPLE_INFLECTIONS_DEFAULT
PARTICIPLE_INFLECTION_IT: tuple[ParticipleInflection, ...] = (
    ParticipleInflection.MasculineSingular,
    ParticipleInflection.FeminineSingular,
    ParticipleInflection.MasculinePlural,
    ParticipleInflection.FemininePlural,
)

PARTICIPLE_INFLECTIONS: dict[
    LangCodeISO639_1,
    tuple[ParticipleInflection, ...],
] = {
    LangCodeISO639_1.fr: PARTICIPLE_INFLECTION_FR,
    LangCodeISO639_1.es: PARTICIPLE_INFLECTION_ES,
    LangCodeISO639_1.ca: PARTICIPLE_INFLECTION_CA,
    LangCodeISO639_1.it: PARTICIPLE_INFLECTION_IT,
    LangCodeISO639_1.pt: PARTICIPLE_INFLECTION_PT,
    LangCodeISO639_1.ro: PARTICIPLE_INFLECTION_RO,
}

# cspell:ignore aáàâeêéèiîïoôöœuûùy aàeéèiìîoóòuùy aàãáeêéiíoóõuúy aáeiíoóuúy aáàâeéèiïoôuûùy aăâeiîouy bcdfghjklmnpqrstvwxyz bcdfghjklmnpqrsșştțţvwxyz bcdfghjklmnñpqrstvwxyz bcçdfghjklmnpqrstvwxyz

ALPHABET = {
    LangCodeISO639_1.fr: {
        "vowels": "aáàâeêéèiîïoôöœuûùy",
        "consonants": "bcçdfghjklmnpqrstvwxyz",
    },
    LangCodeISO639_1.en: {
        "vowels": "aeiouy",
        "consonants": "bcdfghjklmnpqrstvwxyz",
    },
    LangCodeISO639_1.ca: {
        "vowels": "aáàâeéèiïoôuûùy",
        "consonants": "bcdfghjklmnñpqrstvwxyz",
    },
    LangCodeISO639_1.es: {
        "vowels": "aáeiíoóuúy",
        "consonants": "bcdfghjklmnñpqrstvwxyz",
    },
    LangCodeISO639_1.it: {
        "vowels": "aàeéèiìîoóòuùy",
        "consonants": "bcdfghjklmnpqrstvwxyz",
    },
    LangCodeISO639_1.pt: {
        "vowels": "aàãáeêéiíoóõuúy",
        "consonants": "bcçdfghjklmnpqrstvwxyz",
    },
    LangCodeISO639_1.ro: {
        "vowels": "aăâeiîouy",
        "consonants": "bcdfghjklmnpqrsșştțţvwxyz",
    },
}
