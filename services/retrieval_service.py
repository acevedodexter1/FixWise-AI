"""Small, source-linked RAG corpus backed by SQLite FTS5 (with a pure-Python fallback)."""
import json
import logging
import re
import sqlite3
import threading
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from services import brand_service, decision_tree_service as tree
from services import source_service


CORPUS_FILE = Path(__file__).resolve().parent.parent / "knowledge" / "rag_documents.json"
BRAND_CORPUS_FILE = Path(__file__).resolve().parent.parent / "knowledge" / "brand_documents.json"
TRUSTED_HOSTS = brand_service.hosts()
MAX_RESULTS = 3
MAX_CONTEXT_CHARS = 900
_TOKEN = re.compile(r"[\w-]+", re.UNICODE)
_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "did",
    "do", "does", "for", "from", "how", "i", "if", "in", "is", "it", "my",
    "of", "on", "or", "the", "this", "to", "was", "what", "when", "why",
    "with", "you", "your",
}
_INDEX_LOCK = threading.RLock()
_INDEX = None
_INDEX_READY = False


class CorpusError(ValueError):
    """The local evidence corpus is malformed or contains an untrusted source."""


def validate(data, path=CORPUS_FILE):
    """Check an evidence-corpus object before an admin's edit is written to disk."""
    documents = data.get("documents") if isinstance(data, dict) else None
    if not isinstance(documents, list) or not documents:
        raise CorpusError("rag_documents.json needs a non-empty 'documents' list")
    try:
        checked_on = date.fromisoformat(data.get("checked_on", ""))
    except (TypeError, ValueError):
        raise CorpusError("rag_documents.json needs a checked_on date like 2026-10-28") from None

    seen = set()
    for doc in documents:
        if not isinstance(doc, dict):
            raise CorpusError("each evidence document must be an object")
        for field in ("id", "title", "publisher", "url", "applies_to", "content"):
            value = doc.get(field)
            if not isinstance(value, str) or not value.strip():
                raise CorpusError(f"an evidence document needs non-empty '{field}'")
        if doc["id"] in seen:
            raise CorpusError(f"duplicate evidence id '{doc['id']}'")
        seen.add(doc["id"])
        parsed = urlparse(doc["url"])
        if parsed.scheme != "https" or parsed.hostname not in TRUSTED_HOSTS:
            raise CorpusError(f"{doc['id']}: source must use HTTPS on a trusted support host")
        if len(doc["content"]) > 1800:
            raise CorpusError(f"{doc['id']}: curated evidence note exceeds 1800 characters")
        for field in ("categories", "keywords"):
            values = doc.get(field)
            if not isinstance(values, list) or not all(isinstance(value, str) for value in values):
                raise CorpusError(f"{doc['id']}: '{field}' must be a list of strings")
        scopes = doc.get("brands")
        if not isinstance(scopes, list) or not scopes or not all(
            isinstance(item, str) and brand_service.is_known(item) for item in scopes
        ):
            raise CorpusError(f"{doc['id']}: 'brands' must be a non-empty list of known brand keys")
    return documents, checked_on.isoformat()


def _load_corpus(path=None):
    path = CORPUS_FILE if path is None else path
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise CorpusError(f"cannot read {path}: {error}") from error
    return validate(data, path)


DOCUMENTS, CORPUS_CHECKED_ON = _load_corpus()
BRAND_DOCUMENTS, _ = _load_corpus(BRAND_CORPUS_FILE)
DOCUMENTS = DOCUMENTS + BRAND_DOCUMENTS


def _cited_tree_documents():
    """Add only existing decision-tree steps that already have a reviewed trusted citation."""
    docs = []
    for node_id, node in tree.TREE.items():
        if node.get("type") != "step" or not node.get("sources"):
            continue
        for source_id in node["sources"]:
            source = source_service.link(source_id)
            if not source or source["stale"]:
                continue
            content = " ".join(
                str(node.get(field, "")).strip()
                for field in ("title", "do", "why", "expect", "caution", "technical")
                if node.get(field)
            )
            docs.append({
                "id": f"tree_{node_id}_{source_id}", "title": source["title"],
                "publisher": source["publisher"], "url": source["url"],
                "applies_to": source["applies_to"], "categories": [tree.category_of(node_id) or ""],
                "keywords": [node.get("title", ""), node.get("do", "")[:180]],
                "brands": source["brands"],
                "content": content, "checked_on": source["last_reviewed"],
            })
    return docs


ALL_DOCUMENTS = DOCUMENTS + _cited_tree_documents()
DOCUMENT_BY_ID = {doc["id"]: doc for doc in ALL_DOCUMENTS}


def reload():
    """Rebuild the corpus and in-memory index after an admin edit. Raises CorpusError if invalid."""
    global DOCUMENTS, CORPUS_CHECKED_ON, BRAND_DOCUMENTS, ALL_DOCUMENTS, DOCUMENT_BY_ID
    global _INDEX, _INDEX_READY
    with _INDEX_LOCK:
        DOCUMENTS, CORPUS_CHECKED_ON = _load_corpus()
        BRAND_DOCUMENTS, _ = _load_corpus(BRAND_CORPUS_FILE)
        DOCUMENTS = DOCUMENTS + BRAND_DOCUMENTS  # same shape as the module-level state
        ALL_DOCUMENTS = DOCUMENTS + _cited_tree_documents()
        DOCUMENT_BY_ID = {doc["id"]: doc for doc in ALL_DOCUMENTS}
        _INDEX, _INDEX_READY = None, False


def _tokens(text):
    return list(dict.fromkeys(
        token.lower() for token in _TOKEN.findall(text or "")
        if len(token) >= 2 and token.lower() not in _STOP_WORDS
    ))


def _make_index():
    """Build one tiny in-memory index; no database file, model, or third-party dependency."""
    connection = sqlite3.connect(":memory:", check_same_thread=False)
    try:
        connection.execute(
            "CREATE VIRTUAL TABLE rag_docs USING fts5(" 
            "doc_id UNINDEXED, title, category, keywords, content, "
            "publisher UNINDEXED, url UNINDEXED, applies_to UNINDEXED, brands UNINDEXED)"
        )
        connection.executemany(
            "INSERT INTO rag_docs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(
                doc["id"], doc["title"], " ".join(doc["categories"]),
                " ".join(doc["keywords"]), doc["content"], doc["publisher"],
                doc["url"], doc["applies_to"],
                " " + " ".join(doc.get("brands", [brand_service.GENERAL])) + " ",
            ) for doc in ALL_DOCUMENTS],
        )
        connection.commit()
        return connection
    except sqlite3.OperationalError:
        connection.close()
        return None


def _index():
    global _INDEX, _INDEX_READY
    with _INDEX_LOCK:
        if not _INDEX_READY:
            _INDEX = _make_index()
            _INDEX_READY = True
        return _INDEX


def _source_record(doc):
    return {
        "id": doc["id"], "title": doc["title"], "publisher": doc["publisher"],
        "url": doc["url"], "applies_to": doc["applies_to"],
        "brands": list(doc.get("brands", [brand_service.GENERAL])),
        "checked_on": doc.get("checked_on", CORPUS_CHECKED_ON),
    }


def sources_for_ids(ids, brand=None):
    """Resolve known, in-scope corpus ids, preserving corpus order and source URLs."""
    if not isinstance(ids, (list, tuple)):
        return []
    selected = set(item for item in ids if isinstance(item, str))
    allowed = brand_service.allowed(brand)
    results, seen_urls = [], set()
    for doc in ALL_DOCUMENTS:
        if doc["id"] not in selected or doc["url"] in seen_urls:
            continue
        if not allowed.intersection(doc.get("brands", [brand_service.GENERAL])):
            continue
        seen_urls.add(doc["url"])
        results.append(_source_record(doc))
        if len(results) >= MAX_RESULTS:
            break
    return results


def retrieve(query, category_hint=None, limit=MAX_RESULTS, brand=None, model=None, category_filter=None):
    """Return evidence notes scoped to general + the selected brand (never another brand)."""
    text = " ".join(
        part for part in (query, category_hint or "", model or "") if isinstance(part, str)
    )
    terms = _tokens(text)[:24]
    if not terms:
        return []
    safe_limit = max(1, min(int(limit), MAX_RESULTS))
    allowed = brand_service.allowed(brand)
    scope = brand_service.normalize(brand)
    connection = _index()

    if connection is None:
        query_terms = set(terms)
        matches = []
        for doc in ALL_DOCUMENTS:
            if category_filter and category_filter not in doc.get("categories", []):
                continue
            if not allowed.intersection(doc.get("brands", [brand_service.GENERAL])):
                continue
            haystack = set(_tokens(" ".join((
                doc["title"], " ".join(doc["categories"]),
                " ".join(doc["keywords"]), doc["content"],
            ))))
            overlap = len(query_terms & haystack)
            if overlap:
                matches.append((overlap, doc))
        matches.sort(key=lambda item: item[0], reverse=True)
        docs = [doc for _, doc in matches[:safe_limit]]
    else:
        # Each term is quoted before it enters FTS syntax; user text is never executable SQL.
        expression = " OR ".join('"' + term.replace('"', '""') + '"' for term in terms)
        clause = "instr(brands, ' general ') > 0"
        params = [expression]
        if scope and scope != brand_service.GENERAL:
            clause += " OR instr(brands, ?) > 0"
            params.append(f" {scope} ")
        # When a page requires a particular category, fetch the ranked matches and
        # apply the exact category before limiting. Otherwise a better-scoring
        # document from an unrelated topic can be shown as this step's reference.
        params.append(len(ALL_DOCUMENTS) if category_filter else min(len(ALL_DOCUMENTS), max(safe_limit * 4, 12)))
        with _INDEX_LOCK:
            rows = connection.execute(
                "SELECT doc_id FROM rag_docs WHERE rag_docs MATCH ? "
                f"AND ({clause}) ORDER BY bm25(rag_docs, 0, 4.0, 1.0, 2.0, 1.0) LIMIT ?",
                params,
            ).fetchall()
        docs = [
            DOCUMENT_BY_ID[row[0]] for row in rows
            if not category_filter or category_filter in DOCUMENT_BY_ID[row[0]].get("categories", [])
            if allowed.intersection(DOCUMENT_BY_ID[row[0]].get("brands", [brand_service.GENERAL]))
        ][:safe_limit]

    return [{
        **_source_record(doc),
        "content": doc["content"][:MAX_CONTEXT_CHARS],
    } for doc in docs]


def cited_sources(ids, brand=None):
    """Best-effort, brand-scoped citation resolution for previously saved model JSON."""
    try:
        return sources_for_ids(ids, brand=brand)
    except Exception:
        logging.getLogger(__name__).exception("Could not resolve saved RAG citations")
        return []
