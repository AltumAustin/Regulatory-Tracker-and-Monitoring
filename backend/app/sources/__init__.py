from app.sources.base import Source
from app.sources.federal_register import FederalRegisterSource
from app.sources.congress import CongressSource
from app.sources.regulations_gov import RegulationsGovSource
from app.sources.legiscan import LegiScanSource
from app.sources.sec_edgar import SECEdgarSource
from app.sources.eurlex import EURLexSource
from app.sources.uk_gov import UKGovSource
from app.sources.nist import NISTSource
from app.sources.courtlistener import CourtListenerSource
from app.sources.generic_rss import GenericRSSSource

SOURCE_REGISTRY: dict[str, type[Source]] = {
    "federal_register": FederalRegisterSource,
    "congress": CongressSource,
    "regulations_gov": RegulationsGovSource,
    "legiscan": LegiScanSource,
    "sec_edgar": SECEdgarSource,
    "eurlex": EURLexSource,
    "uk_gov": UKGovSource,
    "nist": NISTSource,
    "courtlistener": CourtListenerSource,
    "generic_rss": GenericRSSSource,
}

__all__ = [
    "Source",
    "SOURCE_REGISTRY",
    "FederalRegisterSource",
    "CongressSource",
    "RegulationsGovSource",
    "LegiScanSource",
    "SECEdgarSource",
    "EURLexSource",
    "UKGovSource",
    "NISTSource",
    "CourtListenerSource",
    "GenericRSSSource",
]
