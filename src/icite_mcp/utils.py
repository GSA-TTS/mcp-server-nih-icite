import json
from typing import Any, Optional
import httpx

API_BASE_URL = "https://icite.od.nih.gov"


async def make_api_request(
    path: str,
    params: Optional[dict] = None,
) -> dict:
    """Make a GET request to the iCite API."""
    url = f"{API_BASE_URL}{path}"
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(url, params=params)
        response.raise_for_status()
        return response.json()


def handle_api_error(e: Exception) -> str:
    """Format API errors into actionable messages."""
    if isinstance(e, httpx.HTTPStatusError):
        if e.response.status_code == 404:
            return "Error: Publication not found. Please verify the PMID is correct."
        elif e.response.status_code == 429:
            return "Error: Rate limit exceeded. Please wait before making more requests."
        elif e.response.status_code >= 500:
            return f"Error: iCite API server error ({e.response.status_code}). Please try again later."
        return f"Error: API request failed with status {e.response.status_code}: {e.response.text}"
    elif isinstance(e, httpx.TimeoutException):
        return "Error: Request timed out. The iCite API may be slow — please try again."
    elif isinstance(e, httpx.ConnectError):
        return "Error: Could not connect to iCite API. Please check your network connection."
    return f"Error: Unexpected error: {type(e).__name__}: {e}"


def format_publication(pub: dict[str, Any], fields: Optional[list[str]] = None) -> dict[str, Any]:
    """Filter publication fields if a field list is provided."""
    if not fields:
        return pub
    return {k: v for k, v in pub.items() if k in fields or k == "pmid"}


def format_authors(authors: list[dict]) -> str:
    """Format author list into a readable string."""
    if not authors:
        return "Unknown"
    names = [a.get("fullName", "") for a in authors if a.get("fullName")]
    if len(names) <= 3:
        return ", ".join(names)
    return f"{', '.join(names[:3])}, et al."


def publication_to_markdown(pub: dict[str, Any]) -> str:
    """Convert a publication dict to a markdown-formatted string."""
    lines = []

    title = pub.get("title", "Unknown Title")
    pmid = pub.get("pmid", "")
    lines.append(f"## {title}")
    lines.append(f"**PMID**: {pmid}")

    authors = pub.get("authors", [])
    if authors:
        lines.append(f"**Authors**: {format_authors(authors)}")

    journal = pub.get("journal", "")
    year = pub.get("year", "")
    if journal or year:
        lines.append(f"**Journal**: {journal} ({year})" if journal and year else f"**Journal**: {journal or year}")

    doi = pub.get("doi", "")
    if doi:
        lines.append(f"**DOI**: {doi}")

    lines.append("")
    lines.append("### Citation Metrics")

    citation_count = pub.get("citation_count")
    if citation_count is not None:
        lines.append(f"- **Citation count**: {citation_count}")

    rcr = pub.get("relative_citation_ratio")
    if rcr is not None:
        lines.append(f"- **Relative Citation Ratio (RCR)**: {rcr:.3f}")

    nih_pct = pub.get("nih_percentile")
    if nih_pct is not None:
        lines.append(f"- **NIH Percentile**: {nih_pct:.1f}")

    cpy = pub.get("citations_per_year")
    if cpy is not None:
        lines.append(f"- **Citations per year**: {cpy:.2f}")

    fcr = pub.get("field_citation_rate")
    if fcr is not None:
        lines.append(f"- **Field citation rate**: {fcr:.3f}")

    lines.append("")
    lines.append("### Classification")

    is_research = pub.get("is_research_article")
    if is_research is not None:
        lines.append(f"- **Research article**: {is_research}")

    is_clinical = pub.get("is_clinical")
    if is_clinical is not None:
        lines.append(f"- **Clinical article**: {is_clinical}")

    human = pub.get("human")
    animal = pub.get("animal")
    mol_cell = pub.get("molecular_cellular")
    if any(v is not None for v in [human, animal, mol_cell]):
        lines.append(f"- **Human**: {human or 0:.2f} | **Animal**: {animal or 0:.2f} | **Molecular/Cellular**: {mol_cell or 0:.2f}")

    cited_by = pub.get("cited_by", [])
    if cited_by:
        lines.append("")
        lines.append(f"### Cited By ({len(cited_by)} publications)")
        lines.append(f"PMIDs: {', '.join(str(p) for p in cited_by[:10])}" + (" ..." if len(cited_by) > 10 else ""))

    refs = pub.get("references", [])
    if refs:
        lines.append("")
        lines.append(f"### References ({len(refs)} publications)")
        lines.append(f"PMIDs: {', '.join(str(p) for p in refs[:10])}" + (" ..." if len(refs) > 10 else ""))

    return "\n".join(lines)


def publications_to_json(pubs: list[dict], total: int, offset: int, limit: int) -> str:
    """Format a list of publications as a JSON string with pagination metadata."""
    has_more = total > offset + len(pubs) if total else len(pubs) == limit
    next_offset = offset + len(pubs) if has_more else None
    result = {
        "total": total,
        "count": len(pubs),
        "offset": offset,
        "limit": limit,
        "has_more": has_more,
        "next_offset": next_offset,
        "publications": pubs,
    }
    return json.dumps(result, indent=2)
