import json
from typing import Any

from fastmcp import FastMCP

from .models import GetCitationDataInput, GetPublicationInput
from .utils import (
    format_publication,
    handle_api_error,
    make_api_request,
    publication_to_markdown,
    publications_to_json,
)


def register_tools(mcp: FastMCP) -> None:
    """Register all iCite tools with the MCP server."""

    @mcp.tool(
        name="icite_get_citation_data",
        annotations={
            "title": "Get iCite Citation Data",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
    )
    async def icite_get_citation_data(params: GetCitationDataInput) -> str:
        """Retrieve citation and bibliometric data for one or more publications from NIH iCite.

        Queries the iCite /api/pubs endpoint. The primary use is bulk lookup by PMIDs —
        pass a list of up to 1000 PMIDs to get citation metrics for all of them at once.
        Use the fl parameter to request only the fields you need.

        Key metrics available:
        - relative_citation_ratio: Citations/year normalized to NIH-funded papers in the same
          field and year. RCR > 1 means more cited than average; RCR = 2 means twice as cited.
        - nih_percentile: Percentile rank (0–100) among NIH-funded publications.
        - field_citation_rate: Expected citations/year for a paper in this field and year.
        - citations_per_year: Actual average annual citations.
        - apt: Approximate Potential to Translate — ML-based score (0–1) estimating likelihood
          the paper's findings will be cited in later clinical articles.
        - cited_by_clin: Whether this article has been cited by a clinical research article.
        - human / animal / molecular_cellular: Research focus scores (0–1).

        Args:
            params (GetCitationDataInput):
                - pmids: List of PMIDs to retrieve (up to 1000). Primary filter.
                - year: Restrict to publications from a specific year. Useful with limit/offset
                  to page through a year's worth of publications.
                - fl: Fields to return. Omit for all fields. Example:
                  ["pmid", "title", "relative_citation_ratio", "apt", "cited_by_clin"]
                - limit: Max results (1–1000, default 100).
                - offset: Pagination offset (default 0).

        Returns:
            str: JSON with shape:
            {
                "count": int,
                "offset": int,
                "limit": int,
                "has_more": bool,
                "next_offset": int | null,
                "publications": [{ "pmid": int, ... }, ...]
            }

        Examples:
            - Bulk lookup with selected fields:
              pmids=[28968381, 28324054, 23843509],
              fl=["pmid", "year", "title", "apt", "relative_citation_ratio", "cited_by_clin"]
            - All data for a set of papers: pmids=[28968381, 28324054]
            - Browse all 2022 publications page by page: year=2022, limit=1000, offset=0
        """
        try:
            query_params = params.to_query_params()
            data = await make_api_request("/api/pubs", params=query_params)

            publications: list[dict[str, Any]] = data.get("data", [])
            total: int = data.get("total", len(publications))

            if not publications:
                return json.dumps({"count": 0, "publications": [], "message": "No publications found for the given parameters."})

            return publications_to_json(
                pubs=publications,
                total=total,
                offset=params.offset or 0,
                limit=params.limit or 100,
            )

        except Exception as e:
            return handle_api_error(e)

    @mcp.tool(
        name="icite_get_publication",
        annotations={
            "title": "Get iCite Publication by PMID",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
    )
    async def icite_get_publication(params: GetPublicationInput) -> str:
        """Retrieve detailed iCite data for a single publication by its PubMed ID (PMID).

        Uses the iCite /api/pubs/{pmid} endpoint to fetch comprehensive bibliometric
        data for one specific publication. Returns all available fields including
        citation metrics, classification scores, references, and citing papers.

        iCite metrics included:
        - Relative Citation Ratio (RCR): How cited this paper is relative to NIH papers in same field
        - NIH Percentile: Percentile rank (0-100) among NIH-funded publications
        - Field Citation Rate: Expected citations for papers in this field/year
        - APT (Approximate Potential to Translate): Likelihood of clinical translation
        - Human/Animal/Molecular-Cellular: Research focus classification scores (0-1)

        Args:
            params (GetPublicationInput): Validated input parameters containing:
                - pmid (int): The PubMed ID to retrieve (e.g., 28968444)
                - fields (Optional[List[str]]): Fields to include in response. Available:
                  pmid, title, authors, doi, year, journal, citation_count,
                  relative_citation_ratio, nih_percentile, field_citation_rate,
                  citations_per_year, expected_citations_per_year, is_research_article,
                  is_clinical, human, animal, molecular_cellular, apt, cited_by,
                  references, provisional

        Returns:
            str: Markdown-formatted publication details including:
                - Title, authors, journal, year, DOI
                - Citation metrics (count, RCR, NIH percentile, citations/year)
                - Classification (research/clinical, human/animal/molecular focus)
                - Lists of citing PMIDs and referenced PMIDs (first 10 shown)

            If fields are specified, returns JSON instead:
            {
                "pmid": int,
                "title": str,
                "<field>": <value>,
                ...
            }

        Examples:
            - Get full details: pmid=28968444
            - Get only metrics: pmid=28968444, fields=["pmid","title","citation_count","relative_citation_ratio","nih_percentile"]
            - Check references: pmid=28968444, fields=["pmid","title","references","cited_by"]

        Error Handling:
            - Returns "Error: Publication not found" if PMID does not exist in iCite
            - Returns "Error: Request timed out" if API is unresponsive
            - Returns "Error: Rate limit exceeded" if too many requests
        """
        try:
            data = await make_api_request(f"/api/pubs/{params.pmid}")

            publications = data.get("data", [])
            if not publications:
                return f"Error: No publication found for PMID {params.pmid}. The PMID may not exist in iCite."

            pub = publications[0]

            if params.fields:
                filtered = format_publication(pub, params.fields)
                return json.dumps(filtered, indent=2)

            return publication_to_markdown(pub)

        except Exception as e:
            return handle_api_error(e)
