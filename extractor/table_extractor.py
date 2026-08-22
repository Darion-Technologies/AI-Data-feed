"""Precision table extraction engine combining lattice and stream strategies."""

import re
import logging
from typing import List, Dict, Any, Optional, Tuple
import pandas as pd
from tabulate import tabulate

from .models import ExtractedTable

logger = logging.getLogger(__name__)


class TableExtractor:
    """Extracts tables from PDF pages using multi-strategy heuristics with zero loss."""

    def __init__(
        self,
        min_rows: int = 1,
        min_cols: int = 1,
        detect_borderless: bool = True
    ):
        self.min_rows = min_rows
        self.min_cols = min_cols
        self.detect_borderless = detect_borderless

    @staticmethod
    def clean_cell_text(text: Optional[str]) -> str:
        """Cleans table cell text by removing excessive whitespace and normalizing newlines."""
        if text is None:
            return ""
        # Normalize newlines and whitespace
        cleaned = re.sub(r"[ \t]+", " ", str(text))
        cleaned = re.sub(r"\n\s+", "\n", cleaned)
        return cleaned.strip()

    def process_raw_table(
        self,
        raw_table: List[List[Optional[str]]],
        page_num: int,
        table_idx: int,
        bbox: Tuple[float, float, float, float],
        strategy: str,
        caption: Optional[str] = None
    ) -> Optional[ExtractedTable]:
        """Converts raw table cell matrix into structured ExtractedTable and clean DataFrame."""
        if not raw_table or len(raw_table) < self.min_rows:
            return None

        # Clean all cells
        cleaned_matrix: List[List[str]] = [
            [self.clean_cell_text(cell) for cell in row]
            for row in raw_table
        ]

        # Filter out completely empty rows and columns
        # Filter empty rows
        non_empty_rows = [row for row in cleaned_matrix if any(cell != "" for cell in row)]
        if not non_empty_rows:
            return None

        # Determine max columns
        max_cols = max(len(row) for row in non_empty_rows)
        if max_cols < self.min_cols:
            return None

        # Pad rows to max_cols
        padded_matrix = [
            row + [""] * (max_cols - len(row))
            for row in non_empty_rows
        ]

        # Determine header and data rows
        # If first row contains text in most cells, treat as header
        first_row = padded_matrix[0]
        has_header = any(bool(cell) for cell in first_row)

        if has_header and len(padded_matrix) > 1:
            raw_headers = first_row
            data_rows = padded_matrix[1:]
        elif has_header and len(padded_matrix) == 1:
            # Single row table
            raw_headers = [f"Column_{i+1}" for i in range(max_cols)]
            data_rows = padded_matrix
        else:
            raw_headers = [f"Column_{i+1}" for i in range(max_cols)]
            data_rows = padded_matrix

        # Clean headers to ensure uniqueness and no blanks
        headers: List[str] = []
        seen_headers: Dict[str, int] = {}
        for idx, h in enumerate(raw_headers):
            h_clean = h.replace("\n", " ").strip()
            if not h_clean:
                h_clean = f"Column_{idx+1}"
            if h_clean in seen_headers:
                seen_headers[h_clean] += 1
                h_clean = f"{h_clean}_{seen_headers[h_clean]}"
            else:
                seen_headers[h_clean] = 1
            headers.append(h_clean)

        # Create pandas DataFrame
        df = pd.DataFrame(data_rows, columns=headers)

        # Infer numeric datatypes only when all elements are purely numeric
        for col in df.columns:
            try:
                # Check if non-empty values are purely numeric digits/decimals
                series_str = df[col].astype(str).str.strip()
                non_empty = series_str[series_str != ""]
                if not non_empty.empty and all(re.match(r"^-?\d+(\.\d+)?$", val) for val in non_empty):
                    df[col] = pd.to_numeric(df[col])
            except Exception:
                pass

        # Generate markdown representation for AI models
        try:
            markdown_table = tabulate(df, headers="keys", tablefmt="github", showindex=False)
        except Exception:
            markdown_table = df.to_markdown(index=False) or ""

        table_id = f"table_p{page_num}_{table_idx+1}"

        return ExtractedTable(
            table_id=table_id,
            page_num=page_num,
            bbox=bbox,
            dataframe=df,
            headers=headers,
            raw_matrix=padded_matrix,
            extraction_strategy=strategy,
            confidence=0.95 if strategy == "lattice" else 0.85,
            caption=caption,
            markdown=markdown_table
        )

    def extract_tables_from_plumber_page(
        self,
        plumber_page,
        page_num: int
    ) -> List[ExtractedTable]:
        """Extracts all tables from a pdfplumber page using lattice and stream strategies."""
        extracted_tables: List[ExtractedTable] = []
        found_bboxes = []

        # 1. Lattice Strategy (Explicit table lines)
        lattice_settings = {
            "vertical_strategy": "lines",
            "horizontal_strategy": "lines",
            "snap_y_tolerance": 5,
            "snap_x_tolerance": 5,
            "intersection_y_tolerance": 5,
            "intersection_x_tolerance": 5,
        }

        try:
            tables_lattice = plumber_page.find_tables(table_settings=lattice_settings)
            for idx, tbl in enumerate(tables_lattice):
                raw = tbl.extract()
                bbox = tbl.bbox  # (x0, top, x1, bottom)
                processed = self.process_raw_table(
                    raw_table=raw,
                    page_num=page_num,
                    table_idx=len(extracted_tables),
                    bbox=bbox,
                    strategy="lattice"
                )
                if processed:
                    extracted_tables.append(processed)
                    found_bboxes.append(bbox)
        except Exception as e:
            logger.debug(f"Lattice table extraction warning on page {page_num}: {e}")

        # 2. Stream Strategy (Whitespace / Text Alignment for borderless tables)
        if self.detect_borderless:
            stream_settings = {
                "vertical_strategy": "text",
                "horizontal_strategy": "text",
                "min_words_vertical": 3,
                "min_words_horizontal": 1,
            }
            try:
                tables_stream = plumber_page.find_tables(table_settings=stream_settings)
                for tbl in tables_stream:
                    bbox = tbl.bbox
                    # Check if bbox overlaps with already found lattice tables
                    overlap = any(
                        self._is_overlapping(bbox, existing_bbox)
                        for existing_bbox in found_bboxes
                    )
                    if not overlap:
                        raw = tbl.extract()
                        processed = self.process_raw_table(
                            raw_table=raw,
                            page_num=page_num,
                            table_idx=len(extracted_tables),
                            bbox=bbox,
                            strategy="stream"
                        )
                        # Only keep stream table if it has at least 2 rows & 2 columns
                        if processed and len(processed.dataframe) >= 2 and len(processed.headers) >= 2:
                            extracted_tables.append(processed)
                            found_bboxes.append(bbox)
            except Exception as e:
                logger.debug(f"Stream table extraction warning on page {page_num}: {e}")

        return extracted_tables

    @staticmethod
    def _is_overlapping(
        bbox1: Tuple[float, float, float, float],
        bbox2: Tuple[float, float, float, float],
        threshold: float = 0.5
    ) -> bool:
        """Determines if two bounding boxes overlap significantly."""
        x0_1, y0_1, x1_1, y1_1 = bbox1
        x0_2, y0_2, x1_2, y1_2 = bbox2

        dx = min(x1_1, x1_2) - max(x0_1, x0_2)
        dy = min(y1_1, y1_2) - max(y0_1, y0_2)

        if dx <= 0 or dy <= 0:
            return False

        area_intersection = dx * dy
        area1 = (x1_1 - x0_1) * (y1_1 - y0_1)
        area2 = (x1_2 - x0_2) * (y1_2 - y0_2)
        min_area = min(area1, area2)

        return (area_intersection / min_area) >= threshold if min_area > 0 else False

    @staticmethod
    def stitch_multipage_tables(tables: List[ExtractedTable]) -> List[ExtractedTable]:
        """Identifies and stitches continuous tables that span across adjacent pages with matching schemas."""
        if len(tables) <= 1:
            return tables

        stitched: List[ExtractedTable] = []
        i = 0
        while i < len(tables):
            curr_table = tables[i]
            # Check if next table can be stitched
            while i + 1 < len(tables):
                next_table = tables[i + 1]
                # Condition for stitching: consecutive pages AND identical column headers
                is_consecutive_page = (next_table.page_num == curr_table.page_num + 1)
                headers_match = (
                    len(curr_table.headers) == len(next_table.headers) and
                    [h.lower().strip() for h in curr_table.headers] == [h.lower().strip() for h in next_table.headers]
                )

                if is_consecutive_page and headers_match:
                    # Concatenate dataframes
                    next_df = next_table.dataframe.copy()
                    next_df.columns = curr_table.dataframe.columns
                    combined_df = pd.concat([curr_table.dataframe, next_df], ignore_index=True)
                    
                    try:
                        markdown_table = tabulate(combined_df, headers="keys", tablefmt="github", showindex=False)
                    except Exception:
                        markdown_table = combined_df.to_markdown(index=False) or ""

                    curr_table = ExtractedTable(
                        table_id=f"{curr_table.table_id}_stitched_p{next_table.page_num}",
                        page_num=curr_table.page_num,
                        bbox=curr_table.bbox,
                        dataframe=combined_df,
                        headers=curr_table.headers,
                        raw_matrix=curr_table.raw_matrix + next_table.raw_matrix,
                        extraction_strategy=f"{curr_table.extraction_strategy}+stitched",
                        confidence=curr_table.confidence,
                        caption=curr_table.caption,
                        markdown=markdown_table
                    )
                    i += 1
                else:
                    break
            stitched.append(curr_table)
            i += 1

        return stitched
