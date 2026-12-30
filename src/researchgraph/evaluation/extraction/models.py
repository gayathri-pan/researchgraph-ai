from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AnnotationModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )


class BoundingBox(AnnotationModel):
    x0: float = Field(ge=0)
    y0: float = Field(ge=0)
    x1: float = Field(gt=0)
    y1: float = Field(gt=0)

    @model_validator(mode="after")
    def validate_coordinates(self):
        if self.x1 <= self.x0 or self.y1 <= self.y0:
            raise ValueError("Invalid bounding box")

        return self


class TableData(AnnotationModel):
    headers: list[str] = Field(min_length=1)
    rows: list[list[str]] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_rows(self):
        for row in self.rows:
            if len(row) != len(self.headers):
                raise ValueError("Table column count mismatch")

        return self


class DocumentElement(AnnotationModel):
    element_id: str = Field(min_length=1)

    element_type: Literal[
        "heading",
        "paragraph",
        "equation",
        "table",
        "figure",
        "caption",
        "footnote",
        "reference",
        "header",
        "footer",
    ]

    reading_order: int = Field(ge=1)

    text: str | None = None

    section_level: int | None = Field(default=None, ge=1)

    latex: str | None = None

    table_data: TableData | None = None

    bounding_box: BoundingBox | None = None

    associated_element_id: str | None = None


class PageAnnotation(AnnotationModel):
    paper_id: str
    versioned_id: str
    file_hash: str = Field(pattern=r"^[a-fA-F0-9]{64}$")
    page_number: int = Field(ge=1)

    split: Literal["development", "heldout"]

    layout_type: Literal[
        "single_column",
        "multi_column",
        "mixed",
    ]

    primary_category: Literal[
        "paragraph",
        "complex_layout",
        "equation",
        "table",
        "figure",
    ]

    reference_text: str = Field(min_length=1)

    elements: list[DocumentElement] = Field(min_length=1)

    annotation_status: Literal[
        "draft",
        "verified",
    ] = "draft"

    @model_validator(mode="after")
    def validate_elements(self):
        ids = [element.element_id for element in self.elements]

        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate element IDs")

        orders = [element.reading_order for element in self.elements]

        if sorted(orders) != list(range(1, len(orders) + 1)):
            raise ValueError("Invalid reading order")

        by_id = {element.element_id: element for element in self.elements}

        for element in self.elements:
            if element.element_type == "equation" and not element.latex:
                raise ValueError("Equation requires LaTeX")

            if element.element_type == "table" and not element.table_data:
                raise ValueError("Table requires structured data")

            if element.element_type == "caption":
                target = by_id.get(element.associated_element_id)

                if not target or target.element_type not in {"figure", "table"}:
                    raise ValueError("Invalid caption association")

            if element.element_type not in {"equation", "table", "figure"}:
                if not element.text:
                    raise ValueError("Text content is required")

        return self

    @model_validator(mode="after")
    def validate_primary_category(self):
        required_elements = {
            "paragraph": "paragraph",
            "equation": "equation",
            "table": "table",
            "figure": "figure",
        }

        expected_type = required_elements.get(self.primary_category)

        if expected_type and not any(
            element.element_type == expected_type for element in self.elements
        ):
            raise ValueError(f"Primary category requires at least one {expected_type} element")

        return self
