#!/usr/bin/env python3
"""Fetch recent FPGA AI acceleration papers from ArXiv API, excluding already-read IDs."""

import argparse
import json
import pathlib
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}
REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
HISTORY_PATH = REPO_ROOT / "state" / "history_index.json"

DEFAULT_QUERY = (
    'all:FPGA AND ('
    'all:LLM OR all:transformer OR all:quantization OR all:"systolic array" '
    'OR all:"neural network" OR all:accelerator OR all:attention OR all:HLS'
    ') AND (cat:cs.AR OR cat:cs.DC OR cat:eess.SP OR cat:cs.LG)'
)


def load_used_ids(history_path: pathlib.Path) -> set[str]:
    if not history_path.exists():
        return set()
    try:
        data = json.loads(history_path.read_text(encoding="utf-8"))
        return set(data.get("used_arxiv_ids", []))
    except Exception:
        return set()


def normalize_arxiv_id(raw_id_url: str) -> str:
    # Extract base ID without version suffix, e.g. 2501.12345 from http://arxiv.org/abs/2501.12345v1
    tail = raw_id_url.rstrip("/").split("/")[-1]
    return re.sub(r"v\d+$", "", tail)


def fetch_candidates(max_results: int = 25, top_k: int = 5) -> list[dict]:
    used_ids = load_used_ids(HISTORY_PATH)
    params = urllib.parse.urlencode(
        {
            "search_query": DEFAULT_QUERY,
            "start": 0,
            "max_results": max_results,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
        }
    )
    url = f"https://export.arxiv.org/api/query?{params}"
    req = urllib.request.Request(
        url, headers={"User-Agent": "EdgeAI-Embedded-Daily/1.0 (JobPrep KnowledgeBase)"}
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        xml_bytes = resp.read()

    root = ET.fromstring(xml_bytes)
    candidates = []
    for entry in root.findall("atom:entry", ATOM_NS):
        raw_id = entry.findtext("atom:id", default="", namespaces=ATOM_NS).strip()
        arxiv_id = normalize_arxiv_id(raw_id)
        if not arxiv_id or arxiv_id in used_ids:
            continue

        title = " ".join(
            entry.findtext("atom:title", default="", namespaces=ATOM_NS).split()
        )
        summary = " ".join(
            entry.findtext("atom:summary", default="", namespaces=ATOM_NS).split()
        )
        published = entry.findtext(
            "atom:published", default="", namespaces=ATOM_NS
        ).strip()[:10]
        authors = [
            a.findtext("atom:name", default="", namespaces=ATOM_NS).strip()
            for a in entry.findall("atom:author", ATOM_NS)
        ]
        categories = [
            c.attrib.get("term", "")
            for c in entry.findall("atom:category", ATOM_NS)
            if c.attrib.get("term")
        ]
        candidates.append(
            {
                "arxiv_id": arxiv_id,
                "title": title,
                "published": published,
                "authors": authors[:5],
                "categories": categories,
                "abs_url": f"https://arxiv.org/abs/{arxiv_id}",
                "pdf_url": f"https://arxiv.org/pdf/{arxiv_id}",
                "summary": summary,
            }
        )
        if len(candidates) >= top_k:
            break
    return candidates


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--top", type=int, default=5, help="Number of unseen candidates")
    args = parser.parse_args()
    papers = fetch_candidates(top_k=args.top)
    print(json.dumps(papers, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
