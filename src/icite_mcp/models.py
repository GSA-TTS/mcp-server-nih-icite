from typing import Optional, List
from pydantic import BaseModel, Field, field_validator, ConfigDict


class GetCitationDataInput(BaseModel):
    """Input model for retrieving citation data for multiple publications."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        extra="forbid",
    )

    pmids: Optional[List[int]] = Field(
        default=None,
        description="List of PubMed IDs to retrieve citation data for (e.g., [28968381, 28324054]). Up to 1000 PMIDs at once.",
    )
    year: Optional[int] = Field(
        default=None,
        description="Return publications from this year only (e.g., 2020). Use with limit/offset to page through a year's publications.",
        ge=1800,
        le=2100,
    )
    fl: Optional[List[str]] = Field(
        default=None,
        description=(
            "Fields to include in the response. Omit to return all fields. Available fields: "
            "pmid, title, authors, year, journal, doi, "
            "citation_count, relative_citation_ratio, nih_percentile, field_citation_rate, "
            "citations_per_year, expected_citations_per_year, "
            "apt, cited_by_clin, "
            "is_research_article, is_clinical, human, animal, molecular_cellular, "
            "cited_by, references, provisional"
        ),
    )
    limit: Optional[int] = Field(
        default=100,
        description="Maximum number of results to return (1–1000). Default: 100.",
        ge=1,
        le=1000,
    )
    offset: Optional[int] = Field(
        default=0,
        description="Number of results to skip for pagination. Default: 0.",
        ge=0,
    )

    @field_validator("pmids")
    @classmethod
    def validate_pmids(cls, v: Optional[List[int]]) -> Optional[List[int]]:
        if v is not None and len(v) == 0:
            raise ValueError("pmids list cannot be empty if provided")
        if v is not None and len(v) > 1000:
            raise ValueError("Cannot request more than 1000 PMIDs at once")
        return v

    def to_query_params(self) -> dict:
        """Convert to query parameters for the iCite API."""
        params: dict = {}
        if self.pmids:
            params["pmids"] = ",".join(str(p) for p in self.pmids)
        if self.year is not None:
            params["year"] = self.year
        if self.fl:
            params["fl"] = ",".join(self.fl)
        if self.limit is not None:
            params["limit"] = self.limit
        if self.offset is not None and self.offset > 0:
            params["offset"] = self.offset
        return params


class GetPublicationInput(BaseModel):
    """Input model for retrieving a single publication by PMID."""

    model_config = ConfigDict(
        validate_assignment=True,
        extra="forbid",
    )

    pmid: int = Field(
        ...,
        description="The PubMed ID (PMID) of the publication to retrieve (e.g., 28968444).",
        ge=1,
    )
    fields: Optional[List[str]] = Field(
        default=None,
        description=(
            "List of fields to include in the response. Available fields: "
            "pmid, title, authors, doi, year, journal, citation_count, "
            "relative_citation_ratio, nih_percentile, field_citation_rate, "
            "citations_per_year, expected_citations_per_year, is_research_article, "
            "is_clinical, human, animal, molecular_cellular, apt, cited_by, "
            "references, provisional. Defaults to all fields."
        ),
    )
