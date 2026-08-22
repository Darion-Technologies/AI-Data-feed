"""Data models for universal PDF extraction and AI dataset preparation."""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import pandas as pd


@dataclass
class ExtractedCell:
    """Represents an individual table cell."""
    row_idx: int
    col_idx: int
    text: str
    bbox: Optional[Tuple[float, float, float, float]] = None  # (x0, y0, x1, y1)
    row_span: int = 1
    col_span: int = 1


@dataclass
class ExtractedTable:
    """Represents a structured table extracted from a PDF page."""
    table_id: str
    page_num: int
    bbox: Tuple[float, float, float, float]  # (x0, y0, x1, y1)
    dataframe: pd.DataFrame
    headers: List[str]
    raw_matrix: List[List[str]]
    extraction_strategy: str  # 'lattice', 'stream', or 'ocr'
    confidence: float = 1.0
    caption: Optional[str] = None
    markdown: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "table_id": self.table_id,
            "page_num": self.page_num,
            "bbox": self.bbox,
            "headers": self.headers,
            "rows_count": len(self.dataframe),
            "columns_count": len(self.headers),
            "extraction_strategy": self.extraction_strategy,
            "confidence": self.confidence,
            "caption": self.caption,
            "markdown": self.markdown,
            "records": self.dataframe.to_dict(orient="records")
        }


@dataclass
class ExtractedTextBlock:
    """Represents a paragraph, heading, list item, or key-value block."""
    block_id: str
    page_num: int
    bbox: Tuple[float, float, float, float]
    text: str
    block_type: str  # 'heading_1', 'heading_2', 'paragraph', 'list_item', 'key_value', 'caption', 'header_footer', 'unmapped'
    font_size: float = 10.0
    font_name: str = ""
    is_bold: bool = False
    is_italic: bool = False
    in_table: bool = False


@dataclass
class KeyValuePair:
    """Represents extracted key-value structured data (e.g., Invoice #, Date)."""
    key: str
    value: str
    page_num: int
    bbox: Optional[Tuple[float, float, float, float]] = None
    confidence: float = 1.0


@dataclass
class ExtractedPage:
    """Represents all extracted content from a single PDF page."""
    page_num: int
    width: float
    height: float
    is_scanned: bool
    text_blocks: List[ExtractedTextBlock] = field(default_factory=list)
    tables: List[ExtractedTable] = field(default_factory=list)
    key_values: List[KeyValuePair] = field(default_factory=list)
    raw_text: str = ""
    ocr_applied: bool = False


@dataclass
class ExtractedDocument:
    """Represents the complete parsed PDF document with zero-loss guarantees."""
    file_path: str
    file_name: str
    num_pages: int
    pages: List[ExtractedPage] = field(default_factory=list)
    tables: List[ExtractedTable] = field(default_factory=list)
    full_text: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    key_values: List[KeyValuePair] = field(default_factory=list)
    lossless_verification: Dict[str, Any] = field(default_factory=dict)
