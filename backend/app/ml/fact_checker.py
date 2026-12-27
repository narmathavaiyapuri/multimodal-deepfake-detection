"""
Misinformation / Fact Verification module.
Steps:
  1. Search for evidence using DuckDuckGo (free, no API key required) and Wikipedia.
  2. Rank evidence snippets by semantic similarity to the claim.
  3. Run NLI (cross-encoder/nli-deberta-v3-small) to classify stance per evidence.
  4. Aggregate to SUPPORTED, CONTRADICTED, or UNVERIFIED.
"""
import logging
import time
import re
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

MODEL_KEY = "nli"
EMBED_KEY = "embeddings"
MAX_EVIDENCE = 5
MIN_SIMILARITY = 0.25          # retrieval floor: below this, evidence is dropped outright
RELEVANT_SIMILARITY = 0.50     # aggregation gate: weaker matches may not vote on stance
RELEVANT_KEYWORD_OVERLAP = 3   # topical fallback gate when embeddings are unavailable
MIN_DECISIVE_CONFIDENCE = 0.60        # a lone entailment must be this confident
MIN_DECISIVE_CONFIDENCE_HIGH = 0.90   # a lone contradiction must be this confident
STRONG_STANCE_CONFIDENCE = 0.70       # contradictions below this abstain entirely
PREMISE_MAX_CHARS = 900        # keeps premise+hypothesis inside the NLI token budget


def verify_claim(
    claim: str,
    retriever=None,
    embedder=None,
    nli_model=None,
    label_map=None,
) -> Dict[str, Any]:
    """Analyse a claim.

    Optional injectable components (retriever, embedder, nli_model, label_map)
    exist purely for deterministic testing; production calls pass only the
    claim and use the lazy-loaded models.
    """
    if not claim or not claim.strip():
        return _error("Claim cannot be empty.")

    claim = claim.strip()
    if len(claim) < 10:
        return _error("Claim is too short. Please provide a complete statement.")

    start = time.time()

    # Step 1: Retrieve evidence
    if retriever is not None:
        evidence_items = list(retriever(claim) or [])
    else:
        evidence_items = _retrieve_evidence(claim)

    if not evidence_items:
        elapsed = time.time() - start
        return {
            "success": True,
            "result": "UNVERIFIED",
            "confidence": None,
            "explanation": "No relevant evidence could be retrieved from available sources.",
            "evidence": [],
            "processing_time": round(elapsed, 3),
            "limitations": _limitations(),
        }

    # Step 2: Rank by semantic similarity (retrieval/ranking signal only —
    # similarity is never treated as proof of truth).
    ranked = _rank_by_similarity(claim, evidence_items, embedder=embedder)

    # Step 3: Gate by relevance so unrelated search hits cannot vote.
    claim_terms = _significant_terms(claim)
    relevant, discarded = _partition_relevant(claim_terms, ranked)

    # Step 4: NLI stance classification over relevant evidence only. The
    # hypothesis is the normalised claim; the user-facing claim text is
    # returned unchanged.
    nli_claim = _normalize_text(claim)
    evidence_with_stance = _classify_stances(
        nli_claim, relevant, nli_model=nli_model, label_map=label_map
    )

    # Step 5: Aggregate verdict.
    verdict = _aggregate_verdict(evidence_with_stance, discarded_count=len(discarded))
    elapsed = time.time() - start

    return {
        "success": True,
        "result": verdict["result"],
        "confidence": verdict["confidence"],
        "explanation": verdict["explanation"],
        "evidence": evidence_with_stance[:MAX_EVIDENCE],
        "processing_time": round(elapsed, 3),
        "claim": claim,
        "limitations": _limitations(),
    }


def _significant_terms(text: str) -> set:
    return {
        w.lower().strip("'-")
        for w in re.findall(r"[A-Za-z0-9'-]+", text)
        if len(w) >= 3 and w.lower().strip("'-") not in STOPWORDS
    }


def _partition_relevant(claim_terms: set, evidence: List[Dict]):
    """Split ranked evidence into (relevant, discarded).

    An item is relevant when its semantic similarity clears
    RELEVANT_SIMILARITY, or — when similarity is unavailable — when it shares
    at least RELEVANT_KEYWORD_OVERLAP significant terms with the claim.
    Similarity here only decides *whether* an item may participate; it never
    decides the verdict itself.
    """
    relevant: List[Dict] = []
    discarded: List[Dict] = []
    for item in evidence:
        sim = item.get("similarity_score")
        if sim is not None:
            ok = float(sim) >= RELEVANT_SIMILARITY
        else:
            text_terms = _significant_terms(
                f"{item.get('title', '')} {item.get('snippet', '')}"
            )
            ok = len(claim_terms & text_terms) >= RELEVANT_KEYWORD_OVERLAP
        (relevant if ok else discarded).append(item)
    return relevant, discarded


import html as _html
import unicodedata


def _normalize_text(text: str) -> str:
    """Normalise retrieved text for NLI/embedding inputs.

    Public sources embed non-breaking/thin spaces, zero-width characters,
    compatibility digits, HTML entities, and typographic punctuation. The
    slow DeBERTa tokenizer is highly sensitive to several of these (an
    unnormalised NBSP inside a premise flips entailment to neutral), so all
    premise/hypothesis text is normalised before it reaches any model.
    """
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text)
    replacements = {
        "\u00a0": " ", "\u202f": " ", "\u2009": " ",
        "\u200b": "", "\u200c": "", "\u200d": "", "\ufeff": "",
        "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
        "\u2013": "-", "\u2014": "-", "\u2212": "-",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    text = _html.unescape(text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _premise_text(item: Dict) -> str:
    """Deterministically bounded, normalised premise so that the appended
    hypothesis (the claim) always survives NLI token truncation."""
    title = _normalize_text((item.get("title") or "").strip())
    snippet = _normalize_text((item.get("snippet") or "").strip())
    text = f"{title}. {snippet}".strip(". ")
    if len(text) > PREMISE_MAX_CHARS:
        text = text[:PREMISE_MAX_CHARS].rsplit(" ", 1)[0]
    return _normalize_text(text)


def _softmax3(row) -> list:
    """Return three-label probability mass for an NLI score row.

    Accepts either raw logits (arbitrary magnitudes, softmax applied) or rows
    that are already probabilities (non-negative, summing to ~1, no entry
    above 1) which are only renormalised. Re-softmaxing probability rows
    would compress confident winners below decision thresholds.
    """
    import math
    vals = [float(x) for x in row]
    if len(vals) != 3:
        raise ValueError("Expected three NLI logits")
    total = sum(vals)
    looks_prob = (
        all(v >= 0.0 for v in vals)
        and all(v <= 1.0 for v in vals)
        and 0.98 <= total <= 1.02
    )
    if looks_prob:
        return [v / total for v in vals]
    m = max(vals)
    exps = [math.exp(v - m) for v in vals]
    s = sum(exps)
    return [e / s for e in exps]


def stance_from_scores(scores, label_map: Dict[str, int]) -> tuple:
    """Map an NLI score row (raw logits or probabilities) to (stance,
    softmax probability of the winning label)."""
    probs = _softmax3(scores)
    positions = [
        ("supports", int(label_map.get("entailment", 1))),
        ("contradicts", int(label_map.get("contradiction", 0))),
        ("neutral", int(label_map.get("neutral", 2))),
    ]
    best_stance, best_idx, best_val = None, -1, -1.0
    for stance, idx in positions:
        val = probs[idx]
        if val > best_val:
            best_stance, best_idx, best_val = stance, idx, val
    return best_stance or "neutral", best_val


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0 Safari/537.36 DeepTrace/1.0"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

# Wikimedia requests a descriptive UA with contact information; generic
# browser-style agents are rejected with HTTP 429.
WIKI_HEADERS = {
    "User-Agent": "DeepTrace/1.0 (https://github.com/honeyshell/deeptrace; contact: admin@example.org)",
    "Accept": "application/json",
}


STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being", "to", "of", "in",
    "on", "at", "by", "for", "with", "about", "as", "and", "or", "but", "if", "then",
    "than", "so", "such", "that", "this", "these", "those", "it", "its", "from", "can",
    "could", "will", "would", "should", "shall", "may", "might", "must", "do", "does",
    "did", "has", "have", "had", "not", "no", "yes", "there", "here", "their", "they",
    "them", "he", "she", "his", "her", "you", "your", "we", "our", "i", "my", "me",
    "who", "whom", "which", "what", "when", "where", "why", "how", "all", "any", "some",
    "very", "just", "also", "into", "over", "under", "between", "during", "before",
    "after", "above", "below", "up", "down", "out", "off", "again", "further", "once",
}


def _claim_keywords(claim: str, max_terms: int = 8) -> str:
    """Reduce a claim to its salient keywords — long raw sentences are
    rejected as automated traffic by several public search endpoints."""
    words = re.findall(r"[A-Za-z0-9'-]+", claim)
    seen = []
    for w in words:
        lw = w.lower().strip("'-")
        if lw in STOPWORDS or len(lw) < 3:
            continue
        if lw not in [s.lower() for s in seen]:
            seen.append(w)
        if len(seen) >= max_terms:
            break
    return " ".join(seen) if seen else claim[:80]


def _retrieve_evidence(claim: str) -> List[Dict]:
    evidence = []
    query = _claim_keywords(claim)

    # Try DuckDuckGo first
    ddg_results = _search_duckduckgo(query)
    evidence.extend(ddg_results)

    # Try Wikipedia
    wiki_results = _search_wikipedia(query)
    evidence.extend(wiki_results)

    # Deduplicate by URL
    seen_urls = set()
    deduped = []
    for item in evidence:
        url = item.get("url", "")
        if url and url not in seen_urls:
            seen_urls.add(url)
            deduped.append(item)
        elif not url:
            deduped.append(item)

    return deduped


def _search_duckduckgo(query: str) -> List[Dict]:
    results: List[Dict] = []
    results.extend(_ddg_html(query))
    if not results:
        results.extend(_ddg_lite(query))
    return results


def _extract_ddg_url(href: str) -> str:
    import urllib.parse
    m = re.search(r"uddg=([^&]+)", href or "")
    if m:
        return urllib.parse.unquote(m.group(1))
    if href and href.startswith("http"):
        return href
    return ""


def _ddg_html(query: str) -> List[Dict]:
    try:
        import requests
        from bs4 import BeautifulSoup

        encoded = requests.utils.quote(query)
        url = f"https://html.duckduckgo.com/html/?q={encoded}"
        response = requests.get(url, headers=HEADERS, timeout=15)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")
        results = []
        for result in soup.select(".result")[:8]:
            title_el = result.select_one(".result__title")
            snippet_el = result.select_one(".result__snippet")
            link_el = result.select_one(".result__url")

            title = title_el.get_text(strip=True) if title_el else ""
            snippet = snippet_el.get_text(strip=True) if snippet_el else ""
            source_url = _extract_ddg_url(link_el.get("href", "") if link_el else "")

            if title or snippet:
                source_name = _extract_domain(source_url) if source_url else "DuckDuckGo result"
                results.append({
                    "title": title,
                    "url": source_url,
                    "source": source_name,
                    "snippet": snippet,
                })
        return results
    except Exception as e:
        logger.warning(f"DuckDuckGo HTML search failed: {e}")
        return []


def _ddg_lite(query: str) -> List[Dict]:
    try:
        import requests
        from bs4 import BeautifulSoup

        encoded = requests.utils.quote(query)
        url = f"https://lite.duckduckgo.com/lite/?q={encoded}"
        response = requests.get(url, headers=HEADERS, timeout=15)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")
        results = []
        # lite endpoint: result links, then plain-text snippets in table cells
        links = soup.select("a.result-link")
        snippets = [s.get_text(strip=True) for s in soup.select("td.result-snippet")]
        for i, link in enumerate(links[:8]):
            source_url = _extract_ddg_url(link.get("href", ""))
            results.append({
                "title": link.get_text(strip=True),
                "url": source_url,
                "source": _extract_domain(source_url) if source_url else "DuckDuckGo result",
                "snippet": snippets[i] if i < len(snippets) else "",
            })
        return results
    except Exception as e:
        logger.warning(f"DuckDuckGo lite search failed: {e}")
        return []


def _search_wikipedia(query: str) -> List[Dict]:
    results = _wikipedia_rest_search(query)
    if results:
        return results
    return _wikipedia_action_api(query)


def _wikipedia_rest_search(query: str) -> List[Dict]:
    """Wikipedia REST v1 search — works with a descriptive User-Agent."""
    try:
        import requests
        import re as _re

        resp = requests.get(
            "https://en.wikipedia.org/w/rest.php/v1/search/page",
            params={"q": query, "limit": 6},
            headers=WIKI_HEADERS,
            timeout=15,
        )
        resp.raise_for_status()
        pages = resp.json().get("pages", [])

        results = []
        for p in pages:
            key = p.get("key", "")
            title = p.get("title", "")
            excerpt = _re.sub(r"<[^>]+>", "", p.get("excerpt", ""))
            page_url = f"https://en.wikipedia.org/wiki/{requests.utils.quote(key)}"

            snippet = excerpt
            # Try to enrich with the page summary for a fuller sentence
            try:
                summary_resp = requests.get(
                    f"https://en.wikipedia.org/api/rest_v1/page/summary/{requests.utils.quote(key)}",
                    headers=WIKI_HEADERS,
                    timeout=10,
                )
                if summary_resp.status_code == 200:
                    extract = summary_resp.json().get("extract", "")
                    if extract:
                        snippet = extract[:900]
            except Exception:
                pass

            if title:
                results.append({
                    "title": title,
                    "url": page_url,
                    "source": "Wikipedia",
                    "snippet": snippet,
                })
        return results
    except Exception as e:
        logger.warning(f"Wikipedia REST search failed: {e}")
        return []


def _wikipedia_action_api(query: str) -> List[Dict]:
    try:
        import requests
        params = {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "srlimit": 6,
            "format": "json",
            "origin": "*",
        }
        resp = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params=params,
            headers=WIKI_HEADERS,
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()

        results = []
        for item in data.get("query", {}).get("search", []):
            title = item.get("title", "")
            snippet_raw = item.get("snippet", "")
            # Remove HTML tags from Wikipedia snippet
            snippet = re.sub(r"<[^>]+>", "", snippet_raw)
            page_url = f"https://en.wikipedia.org/wiki/{requests.utils.quote(title.replace(' ', '_'))}"
            results.append({
                "title": title,
                "url": page_url,
                "source": "Wikipedia",
                "snippet": snippet,
            })
        return results
    except Exception as e:
        logger.warning(f"Wikipedia search failed: {e}")
        return []


def _rank_by_similarity(claim: str, evidence: List[Dict], embedder=None) -> List[Dict]:
    if embedder is None:
        from app.ml.model_manager import get_model
        embedder = get_model(EMBED_KEY)

    if embedder is None:
        logger.warning("Embedding model unavailable; using text overlap similarity")
        return _rank_by_overlap(claim, evidence)

    try:
        import numpy as np
        texts = [_premise_text(e) or "N/A" for e in evidence]

        all_texts = [claim] + texts
        embeddings = embedder.encode(all_texts, batch_size=16)
        claim_emb = embeddings[0]
        evidence_embs = embeddings[1:]

        from sklearn.metrics.pairwise import cosine_similarity
        sims = cosine_similarity([claim_emb], evidence_embs)[0]

        for i, item in enumerate(evidence):
            item["similarity_score"] = round(float(sims[i]), 4)

        ranked = sorted(evidence, key=lambda x: x.get("similarity_score", 0), reverse=True)
        return [r for r in ranked if r.get("similarity_score", 0) >= MIN_SIMILARITY]

    except Exception as e:
        logger.warning(f"Similarity ranking failed: {e}")
        return evidence


def _rank_by_overlap(claim: str, evidence: List[Dict]) -> List[Dict]:
    """Simple word-overlap fallback when embedding model is unavailable."""
    claim_words = set(claim.lower().split())
    for item in evidence:
        text = f"{item.get('title', '')} {item.get('snippet', '')}".lower()
        words = set(text.split())
        overlap = len(claim_words & words) / max(len(claim_words), 1)
        item["similarity_score"] = round(overlap, 4)
    return sorted(evidence, key=lambda x: x.get("similarity_score", 0), reverse=True)


def _classify_stances(claim: str, evidence: List[Dict], nli_model=None, label_map=None) -> List[Dict]:
    from app.ml.model_manager import get_model, get_nli_label_map
    if nli_model is None:
        nli_model = get_model(MODEL_KEY)
    if label_map is None:
        label_map = get_nli_label_map()

    if nli_model is None:
        for item in evidence:
            item["stance"] = "neutral"
            item["stance_confidence"] = None
        return evidence

    if not evidence:
        # Empty pair lists make some CrossEncoder backends raise; there is
        # nothing to classify anyway.
        return evidence

    try:
        # Premise = evidence text (bounded by _premise_text), hypothesis = the
        # claim. The pair is ordered premise-first because the CrossEncoder
        # appends truncation to the tail; pre-truncation guarantees the
        # hypothesis always reaches the model.
        pairs = [(_premise_text(e), claim) for e in evidence]
        scores = nli_model.predict(pairs)

        import numpy as np
        if len(scores) != len(evidence):
            # Some backends return fewer rows than input pairs; classify what
            # exists and leave the rest explicitly neutral rather than crash.
            logger.warning(
                "NLI returned %d score rows for %d pairs", len(scores), len(evidence)
            )
        n_scored = min(len(scores), len(evidence))
        for i in range(n_scored):
            item = evidence[i]
            s = scores[i]
            if isinstance(s, (list, np.ndarray)) and len(s) == 3:
                stance, win_prob = stance_from_scores(s, label_map)
                item["stance"] = stance
                item["stance_confidence"] = round(win_prob, 4)
            else:
                # Binary output or single score — treat as weak signal.
                score_val = float(s) if hasattr(s, '__float__') else 0.5
                item["stance"] = "supports" if score_val > 0.5 else "contradicts"
                item["stance_confidence"] = round(abs(score_val), 4)
        # Items without a scored row stay explicitly neutral.
        for item in evidence[n_scored:]:
            item.setdefault("stance", "neutral")
            item.setdefault("stance_confidence", None)
        return evidence
    except Exception as e:
        logger.warning(f"NLI stance classification failed: {e}")
        for item in evidence:
            item["stance"] = "neutral"
            item["stance_confidence"] = None
        return evidence


def _aggregate_verdict(evidence: List[Dict], discarded_count: int = 0) -> Dict:
    if not evidence:
        base = {
            "result": "UNVERIFIED",
            "confidence": None,
        }
        if discarded_count:
            base["explanation"] = (
                f"{discarded_count} retrieved item(s) were topically unrelated to the claim "
                "and were excluded; no sufficiently relevant evidence remained to assess it."
            )
        else:
            base["explanation"] = "No evidence was available for analysis."
        return base

    stances = [e.get("stance", "neutral") for e in evidence]
    supports = stances.count("supports")
    contradicts = stances.count("contradicts")
    total = len(stances)

    support_ratio = supports / total
    contradict_ratio = contradicts / total
    discarded_note = (
        f" {discarded_count} unrelated retrieved item(s) were excluded from voting."
        if discarded_count
        else ""
    )

    # Verdicts are decided by informative stances only: entailment and
    # contradiction. NLI 'neutral' means the premise neither confirms nor
    # refutes the claim, so neutrals abstain rather than dilute a decision.
    # Weak contradictions (< STRONG_STANCE_CONFIDENCE) abstain as well: small
    # NLI models emit borderline false contradictions on adjacent-topic pages
    # (a rotation page versus an orbit claim), and such noise must not veto
    # a confident entailment nor decide a verdict alone. Decisive rules:
    #   SUPPORTED    — >=1 entailment, no strong contradiction, and either
    #                  multiple entailments or one confident entailment.
    #   CONTRADICTED — >=2 strong contradictions, or one very confident
    #                  contradiction with no support.
    # Any conflict between strong stances stays UNVERIFIED.
    strong_contras = [
        e for e in evidence
        if e.get("stance") == "contradicts"
        and (e.get("stance_confidence") or 0.0) >= STRONG_STANCE_CONFIDENCE
    ]
    weak_contras = [
        e for e in evidence
        if e.get("stance") == "contradicts"
        and (e.get("stance_confidence") or 0.0) < STRONG_STANCE_CONFIDENCE
    ]
    max_support_conf = max(
        (e.get("stance_confidence") or 0.0 for e in evidence if e.get("stance") == "supports"),
        default=0.0,
    )
    max_contra_conf = max(
        (e.get("stance_confidence") or 0.0 for e in strong_contras),
        default=0.0,
    )
    decisive_support = (
        supports >= 1
        and not strong_contras
        and (supports >= 2 or max_support_conf >= MIN_DECISIVE_CONFIDENCE)
    )
    decisive_contradiction = (
        contradicts >= 2
        or (
            len(strong_contras) == 1
            and supports == 0
            and max_contra_conf >= MIN_DECISIVE_CONFIDENCE_HIGH
        )
    )

    if decisive_support:
        return {
            "result": "SUPPORTED",
            "confidence": round(support_ratio * 100, 1),
            "explanation": (
                f"{supports} of {total} relevant evidence item(s) are consistent with the claim."
                f"{discarded_note} Similarity was used only to rank and filter retrieved "
                "sources; the verdict rests on textual entailment, which is not proof of truth."
            ),
        }
    if decisive_contradiction:
        return {
            "result": "CONTRADICTED",
            "confidence": round(contradict_ratio * 100, 1),
            "explanation": (
                f"{contradicts} of {total} relevant evidence item(s) conflict with the claim."
                f"{discarded_note} Review the cited sources directly before acting on this."
            ),
        }

    # Mixed, conflicting, or purely neutral evidence stays UNVERIFIED.
    if supports > 0 and strong_contras:
        explanation = (
            f"Evidence is conflicting: {supports} item(s) support and "
            f"{len(strong_contras)} strongly contradict the claim. "
            "No reliable verdict can be issued."
        )
    elif supports > 0 and weak_contras:
        explanation = (
            f"{supports} item(s) support the claim, but "
            f"{len(weak_contras)} low-confidence contradiction(s) prevent a "
            "confident verdict."
        )
    else:
        explanation = (
            "Relevant evidence does not clearly entail or contradict this claim. "
            "Consider consulting authoritative sources directly."
        )
    return {
        "result": "UNVERIFIED",
        "confidence": None,
        "explanation": explanation + discarded_note,
    }


def _extract_domain(url: str) -> str:
    try:
        from urllib.parse import urlparse
        parsed = urlparse(url)
        domain = parsed.netloc.replace("www.", "")
        return domain if domain else url[:40]
    except Exception:
        return url[:40]


def _limitations():
    return [
        "Evidence is retrieved from public web search and Wikipedia — sources are not fact-checked.",
        "Semantic similarity measures text relatedness, not factual truth.",
        "NLI classification reflects textual stance, not independent verification.",
        "Claims about recent events may not have indexed evidence.",
        "Never treat SUPPORTED or CONTRADICTED as a definitive verdict without independent expert review.",
        "Internet retrieval may fail due to network conditions or search engine availability.",
    ]


def _error(msg: str) -> Dict[str, Any]:
    return {"success": False, "error": msg}
