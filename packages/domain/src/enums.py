from enum import Enum

class SourceTier(int, Enum):
    TIER_1 = 1
    TIER_2 = 2
    TIER_3 = 3

class LegalReviewStatus(str, Enum):
    REQUIRED = "required"
    PENDING = "pending"
    APPROVED = "approved"
    BLOCKED = "blocked"

class ConnectorType(str, Enum):
    API = "api"
    BULK = "bulk"
    HTTP = "http_scrape"
    HEADLESS = "headless"
    UNKNOWN = "unknown"

class ParserMethod(str, Enum):
    HTML = "html"
    PDF = "pdf"
    OCR = "ocr"
    JSON = "json"
    XML = "xml"
    MIXED = "mixed"
    UNKNOWN = "unknown"
