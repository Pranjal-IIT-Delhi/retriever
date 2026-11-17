import re
from typing import Any, Dict, List, Set, Tuple


def hydrate_citations(text: str, sources: List[Dict[str, Any]]) -> Tuple[str, str]:
    """
    Transforms raw numeric citations ([1], [2], [1, 2], [1][2], [Source 1])
    into interactive domain badges [[domain]](url) inspired by Google Search AI / Perplexica.
    Deterministically builds a 'Sources & Verified Evidence' markdown table with Google favicons.

    Returns:
        (hydrated_text, sources_table_markdown)
    """
    if not sources:
        return text, ""

    source_map: Dict[int, Dict[str, Any]] = {
        int(s["index"]): s for s in sources if "index" in s and s.get("url")
    }
    if not source_map:
        return text, ""

    cited_indices: Set[int] = set()

    def replace_citation(match: re.Match) -> str:
        raw_content = match.group(1)
        # Parse all numbers in this citation
        nums = [int(n) for n in re.findall(r"\d+", raw_content)]
        valid_nums = [n for n in nums if n in source_map]
        if not valid_nums:
            return match.group(0)

        for n in valid_nums:
            cited_indices.add(n)

        primary = source_map[valid_nums[0]]
        domain = primary.get("domain") or "source"
        url = primary.get("url") or "#"

        if len(valid_nums) == 1:
            return f"[[{domain}]]({url})"
        else:
            extra = len(valid_nums) - 1
            secondary_url = source_map[valid_nums[1]].get("url") or url
            return f"[[{domain}]]({url}) [[+{extra}]]({secondary_url})"

    # Handle [1], [1, 2], [Source 1]
    hydrated = re.sub(
        r"\[(?:Source\s*)?(\d+(?:[\s,]+\d+)*)\]",
        replace_citation,
        text,
    )

    # Handle adjacent citations like [1][2]
    hydrated = re.sub(
        r"\[(\d+)\]\[(\d+)\]",
        lambda m: replace_citation(
            re.match(r"(.*)", f"[{m.group(1)}, {m.group(2)}]")  # type: ignore
        ),
        hydrated,
    )

    # Deterministically construct the Sources & Verified Evidence table
    active_indices = sorted(cited_indices if cited_indices else source_map.keys())
    table_lines = [
        "### Sources & Verified Evidence",
        "| ID | Domain | Title | Favicon |",
        "| :--- | :--- | :--- | :---: |",
    ]

    for idx in active_indices:
        s = source_map[idx]
        domain = s.get("domain") or "source"
        title = (s.get("title") or "Source Reference").replace("|", "-").strip()
        url = s.get("url") or "#"
        favicon_html = (
            f'<img src="https://s2.googleusercontent.com/s2/favicons?domain_url={domain}&sz=16" '
            f'width="16" height="16" alt="{domain}" />'
        )
        table_lines.append(f"| [{idx}] | [{domain}]({url}) | {title} | {favicon_html} |")

    sources_table = "\n".join(table_lines)
    return hydrated, sources_table
