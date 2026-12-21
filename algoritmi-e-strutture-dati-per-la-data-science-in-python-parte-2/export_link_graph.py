"""Export the internal link graph of the blog from the Ghost Admin API.

Reads every published post (paginated, limit=100), extracts links pointing to
another published post, and freezes the graph into link-graph.csv (edges) and
link-graph-meta.json (V, E, export date, post list).

Usage: /workspace/hermes/opt/venv/bin/python export_link_graph.py
"""
import csv, json, re, sys, datetime
from collections import defaultdict
from html.parser import HTMLParser
from urllib.parse import urlparse

sys.path.insert(0, "/workspace/hermes/opt")
import ghost_api

HOSTS = {"www.diariodiunanalista.it", "diariodiunanalista.it"}
BASE = "/workspace/team/blog/drafts/algoritmi-e-strutture-dati-per-la-data-science-in-python-parte-2"


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            for k, v in attrs:
                if k == "href" and v:
                    self.hrefs.append(v)


def fetch_published():
    posts, page = [], 1
    while True:
        r = ghost_api.api("GET", f"posts/?limit=100&page={page}&filter=status:published&formats=html&fields=id,slug,title,url,published_at,html")
        batch = r["posts"]
        posts.extend(batch)
        pag = r["meta"]["pagination"]
        if page >= pag["pages"]:
            break
        page += 1
    return posts


def internal_slug(href, known):
    """Return the post slug a href points to, or None."""
    href = href.strip()
    if href.startswith("#") or href.startswith("mailto:") or href.startswith("javascript:"):
        return None
    p = urlparse(href)
    if p.scheme and p.scheme not in ("http", "https"):
        return None
    if p.netloc and p.netloc not in HOSTS:
        return None
    if not p.netloc and not href.startswith("/"):
        return None
    path = p.path.strip("/")
    parts = [x for x in path.split("/") if x]
    if parts and parts[0] == "posts":
        parts = parts[1:]
    if not parts:
        return None
    slug = parts[-1]
    # Post URLs on the site are /posts/<slug>/ ; legacy may be /<slug>/
    if slug in known:
        return slug
    return None


def main():
    posts = fetch_published()
    slugs = {p["slug"] for p in posts}
    title = {p["slug"]: p["title"] for p in posts}
    edges = set()
    for p in posts:
        parser = Links()
        parser.feed(p.get("html") or "")
        for href in parser.hrefs:
            target = internal_slug(href, slugs)
            if target and target != p["slug"]:
                edges.add((p["slug"], target))
    edges = sorted(edges)
    out_degree = defaultdict(int)
    in_degree = defaultdict(int)
    for a, b in edges:
        out_degree[a] += 1
        in_degree[b] += 1

    with open(f"{BASE}/link-graph.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["source", "target"])
        w.writerows(edges)

    meta = {
        "exported_at": datetime.date.today().isoformat(),
        "source": "Ghost Admin API, /ghost/api/admin/posts/?filter=status:published&formats=html",
        "V": len(slugs),
        "E": len(edges),
        "nodes_isolated": sorted(s for s in slugs if out_degree[s] == 0 and in_degree[s] == 0),
        "top_out": sorted(((out_degree[s], s) for s in slugs), reverse=True)[:5],
        "top_in": sorted(((in_degree[s], s) for s in slugs), reverse=True)[:5],
        "posts": [{"slug": p["slug"], "title": p["title"], "published_at": p["published_at"], "url": p["url"]} for p in posts],
    }
    with open(f"{BASE}/link-graph-meta.json", "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=1)
    print(f"post pubblicati V={len(slugs)} · archi interni E={len(edges)}")
    print("top out:", meta["top_out"][:3])
    print("top in:", meta["top_in"][:3])
    print("isolati:", len(meta["nodes_isolated"]))
    print("esempio:", edges[:3])


if __name__ == "__main__":
    main()
