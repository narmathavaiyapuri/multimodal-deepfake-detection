"""Deterministic tests for the Misinformation & Fact Verification module.

Retrieval, embedding, and NLI inference are replaced with fakes so verdict
logic, label mapping, relevance gating, and pair construction are exercised
without network access or model downloads. No specific claim (e.g. a
celestial mechanics example) is special-cased anywhere.
"""
import math

import pytest

from app.ml import fact_checker as fc
from app.ml.model_manager import resolve_nli_label_map


# ─── fakes ─────────────────────────────────────────────────────────────────

class FakeEmbedder:
    """Encodes text → unit vector. The claim text maps to the basis vector
    [1, 0]; each evidence marker maps to [s, sqrt(1-s^2)] so its cosine
    similarity with the claim is exactly the s supplied by the test."""

    def __init__(self, marker_to_sim: dict, claim_text: str):
        self.marker_to_sim = marker_to_sim
        self.claim_text = claim_text

    def encode(self, texts, batch_size=16):
        import numpy as np

        vecs = []
        for t in texts:
            if t == self.claim_text:
                vecs.append([1.0, 0.0])
                continue
            sim = None
            for marker, s in self.marker_to_sim.items():
                if marker in t:
                    sim = s
                    break
            sim = 0.9 if sim is None else sim
            second = math.sqrt(max(0.0, 1.0 - sim * sim))
            vecs.append([sim, second])
        return np.array(vecs)


class FakeNLI:
    """Returns one three-score row per pair. Scores are arranged so the
    winning index matches the stance requested for that premise marker,
    respecting the label map supplied by the test. `win` sets the winner's
    softmax score so confidence thresholds are testable."""

    def __init__(self, marker_to_stance: dict, label_map: dict, win: float = 0.90):
        self.marker_to_stance = marker_to_stance
        self.label_map = label_map
        self.win = win
        self.pairs = []

    def predict(self, pairs):
        rows = []
        for premise, hypothesis in pairs:
            self.pairs.append((premise, hypothesis))
            stance = None
            for marker, st in self.marker_to_stance.items():
                if marker in premise:
                    stance = st
                    break
            stance = stance or "neutral"
            idx_by_stance = {
                "supports": self.label_map["entailment"],
                "contradicts": self.label_map["contradiction"],
                "neutral": self.label_map["neutral"],
            }
            lose = round((1.0 - self.win) / 2.0, 4)
            row = [lose, lose, lose]
            row[idx_by_stance[stance]] = self.win
            rows.append(row)
        return rows


def _ev(marker: str, title: str = "", snippet: str = "") -> dict:
    return {
        "title": title or marker,
        "url": f"https://example.org/{marker}",
        "source": "example.org",
        "snippet": f"{snippet} [{marker}]",
    }


REAL_CHECKPOINT_MAP = {"contradiction": 0, "entailment": 1, "neutral": 2}
PERMUTED_MAP = {"contradiction": 1, "entailment": 2, "neutral": 0}


CLAIM_TEXT = "A specific test claim about a documented topic."


def _run(evidence, sims, stances, label_map=REAL_CHECKPOINT_MAP, win=0.90):
    embedder = FakeEmbedder({m: s for m, s in sims.items()}, CLAIM_TEXT)
    nli = FakeNLI({m: st for m, st in stances.items()}, label_map, win=win)
    retriever = lambda claim: list(evidence)
    verify = getattr(fc, "_original_verify_claim", fc.verify_claim)
    result = verify(
        CLAIM_TEXT,
        retriever=retriever,
        embedder=embedder,
        nli_model=nli,
        label_map=label_map,
    )
    return result, nli


# ─── verdict behaviour ──────────────────────────────────────────────────────

def test_supported_claim_majority_entailment():
    result, _ = _run(
        evidence=[_ev("srcA"), _ev("srcB"), _ev("srcC")],
        sims={"srcA": 0.82, "srcB": 0.77, "srcC": 0.60},
        stances={"srcA": "supports", "srcB": "supports", "srcC": "neutral"},
    )
    assert result["success"] is True
    assert result["result"] == "SUPPORTED"
    assert result["confidence"] == round(2 / 3 * 100, 1)
    assert all(e["stance"] in ("supports", "neutral") for e in result["evidence"])
    assert "not proof of truth" in result["explanation"]


def test_retrieved_text_normalisation_strips_nbsp_entities_and_controls():
    # Regression for the live bug: Wikipedia snippets embed NBSP/zero-width
    # characters and HTML entities; the slow DeBERTa tokenizer flips
    # entailment to neutral on unnormalised premises.
    item = _ev(
        "norm",
        title="Claim\u00a0Topic",
        snippet="The claim is supported &amp; documented\u200b today.\u00a0",
    )
    premise = fc._premise_text(item)
    assert "\u00a0" not in premise
    assert "\u200b" not in premise
    assert "&amp;" not in premise and "&" in premise
    assert "  " not in premise  # collapsed whitespace
    assert premise.startswith("Claim Topic.")


def test_hypothesis_is_normalised_claim():
    class RecordingNLI(FakeNLI):
        def predict(self, pairs):
            self.seen = list(pairs)
            return [[0.05, 0.90, 0.05]] * len(pairs)

    nli = RecordingNLI({"norm": "supports"}, REAL_CHECKPOINT_MAP)
    embedder = FakeEmbedder({"norm": 0.9}, CLAIM_TEXT + "\u00a0")
    result = getattr(fc, "_original_verify_claim", fc.verify_claim)(
        CLAIM_TEXT,
        retriever=lambda c: [_ev("norm")],
        embedder=embedder,
        nli_model=nli,
        label_map=REAL_CHECKPOINT_MAP,
    )
    assert result["result"] == "SUPPORTED"
    premise, hypothesis = nli.seen[0]
    assert hypothesis == fc._normalize_text(CLAIM_TEXT)
    assert "\u00a0" not in hypothesis


def test_supported_claim_single_relevant_entailment():
    result, _ = _run(
        evidence=[_ev("only")],
        sims={"only": 0.88},
        stances={"only": "supports"},
    )
    assert result["result"] == "SUPPORTED"
    assert result["confidence"] == 100.0


def test_contradicted_claim_majority_contradiction():
    result, _ = _run(
        evidence=[_ev("negA"), _ev("negB"), _ev("negC")],
        sims={"negA": 0.81, "negB": 0.74, "negC": 0.62},
        stances={"negA": "contradicts", "negB": "contradicts", "negC": "neutral"},
    )
    assert result["result"] == "CONTRADICTED"
    assert result["confidence"] == round(2 / 3 * 100, 1)


def test_unverified_when_all_neutral():
    result, _ = _run(
        evidence=[_ev("neuA"), _ev("neuB")],
        sims={"neuA": 0.80, "neuB": 0.70},
        stances={"neuA": "neutral", "neuB": "neutral"},
    )
    assert result["result"] == "UNVERIFIED"
    assert result["confidence"] is None


def test_irrelevant_evidence_is_excluded_from_voting():
    # Even if the (fake) NLI would 'support' them, low-similarity items must
    # not be allowed to vote on the verdict.
    result, _ = _run(
        evidence=[_ev("weak1"), _ev("weak2")],
        sims={"weak1": 0.20, "weak2": 0.30},
        stances={"weak1": "supports", "weak2": "supports"},
    )
    assert result["result"] == "UNVERIFIED"
    assert result["evidence"] == []
    assert "excluded" in result["explanation"]


def test_conflicting_evidence_is_unverified():
    result, _ = _run(
        evidence=[_ev("pro1"), _ev("pro2"), _ev("con1")],
        sims={"pro1": 0.85, "pro2": 0.70, "con1": 0.66},
        stances={"pro1": "supports", "pro2": "supports", "con1": "contradicts"},
    )
    assert result["result"] == "UNVERIFIED"
    assert result["confidence"] is None
    assert "conflicting" in result["explanation"].lower()


def test_neutral_items_abstain_and_single_entailment_decides():
    # NLI neutral means the premise neither confirms nor refutes the claim;
    # it must not dilute a decision, so one entailment with zero
    # contradictions resolves SUPPORTED.
    result, _ = _run(
        evidence=[_ev("a"), _ev("b"), _ev("c")],
        sims={"a": 0.8, "b": 0.7, "c": 0.6},
        stances={"a": "supports", "b": "neutral", "c": "neutral"},
    )
    assert result["result"] == "SUPPORTED"
    # Confidence still reflects the share of relevant evidence that entailed.
    assert result["confidence"] == round(1 / 3 * 100, 1)


# ─── NLI pair construction (premise/hypothesis truncation regression) ───────

def test_nli_pairs_keep_hypothesis_and_bound_premise():
    long_snippet = ("word " * 600).strip()
    result, nli = _run(
        evidence=[_ev("long", snippet=long_snippet)],
        sims={"long": 0.9},
        stances={"long": "supports"},
    )
    assert result["result"] == "SUPPORTED"
    assert len(nli.pairs) == 1
    premise, hypothesis = nli.pairs[0]
    # Hypothesis must be the claim itself, untruncated.
    assert hypothesis == CLAIM_TEXT
    # Premise must stay within the bounded budget so the hypothesis survives
    # the CrossEncoder's max_length truncation.
    assert len(premise) <= fc.PREMISE_MAX_CHARS + 2
    # Premise carries the evidence content (not the claim).
    assert "long" in premise or "word" in premise


# ─── NLI label mapping ──────────────────────────────────────────────────────

def test_label_map_resolution_for_real_checkpoint_order():
    mapping = resolve_nli_label_map({0: "contradiction", 1: "entailment", 2: "neutral"})
    assert mapping == {"contradiction": 0, "entailment": 1, "neutral": 2}


def test_label_map_resolution_for_permuted_checkpoint_order():
    mapping = resolve_nli_label_map({0: "neutral", 1: "contradiction", 2: "entailment"})
    assert mapping == {"contradiction": 1, "entailment": 2, "neutral": 0}


def test_label_map_falls_back_to_canonical_order():
    assert resolve_nli_label_map(None) == {"contradiction": 0, "entailment": 1, "neutral": 2}
    assert resolve_nli_label_map({}) == {"contradiction": 0, "entailment": 1, "neutral": 2}


def test_stance_from_scores_respects_permuted_label_map():
    # Entailment sits at index 2 in the permuted checkpoint; the winning
    # score placed there must yield 'supports'. The original bug hardcoded
    # index ordering and would have returned 'neutral'.
    scores = [0.90, 0.05, 0.05]  # winner at index 0 = 'neutral' position
    assert fc.stance_from_scores(scores, PERMUTED_MAP)[0] == "neutral"
    scores = [0.05, 0.90, 0.05]  # winner at index 1 = 'contradiction' position
    assert fc.stance_from_scores(scores, PERMUTED_MAP)[0] == "contradicts"
    scores = [0.05, 0.05, 0.90]  # winner at index 2 = 'entailment' position
    assert fc.stance_from_scores(scores, PERMUTED_MAP)[0] == "supports"


def test_stance_from_scores_normalises_raw_logits_to_probabilities():
    # Raw logits (e.g. [-2.3, 0.09, 2.6]) must be softmaxed so confidence
    # thresholds operate on probability mass, not logit magnitude.
    stance, prob = fc.stance_from_scores([-2.3, 0.09, 2.6], REAL_CHECKPOINT_MAP)
    assert stance == "neutral"
    assert 0.5 < prob <= 1.0
    stance, prob = fc.stance_from_scores([-4.2, 4.8, -0.9], REAL_CHECKPOINT_MAP)
    assert stance == "supports"
    assert prob > 0.95


def test_permuted_label_map_still_yields_supported_verdict():
    # End-to-end guard: a checkpoint whose labels are permuted must produce
    # the same verdict as the canonical checkpoint when entailment wins.
    result, _ = _run(
        evidence=[_ev("p1"), _ev("p2")],
        sims={"p1": 0.86, "p2": 0.72},
        stances={"p1": "supports", "p2": "supports"},
        label_map=PERMUTED_MAP,
    )
    assert result["result"] == "SUPPORTED"
    assert all(e["stance"] == "supports" for e in result["evidence"])


def test_permuted_label_map_can_yield_contradicted_verdict():
    result, _ = _run(
        evidence=[_ev("q1"), _ev("q2")],
        sims={"q1": 0.83, "q2": 0.70},
        stances={"q1": "contradicts", "q2": "contradicts"},
        label_map=PERMUTED_MAP,
    )
    assert result["result"] == "CONTRADICTED"


# ─── input validation ────────────────────────────────────────────────────────

def test_empty_claim_is_rejected_without_retrieval():
    called = {"n": 0}

    def retriever(_):
        called["n"] += 1
        return []

    out = getattr(fc, "_original_verify_claim", fc.verify_claim)("", retriever=retriever)
    assert out["success"] is False
    assert called["n"] == 0


def test_no_evidence_means_unverified():
    result, _ = _run(evidence=[], sims={}, stances={})
    assert result["success"] is True
    assert result["result"] == "UNVERIFIED"
    assert result["evidence"] == []


def test_nli_returning_fewer_rows_leaves_rest_neutral():
    class ShortNLI(FakeNLI):
        def predict(self, pairs):
            rows = super().predict(pairs)
            return rows[:-1]  # simulate a backend dropping the last pair

    embedder = FakeEmbedder({"m1": 0.9, "m2": 0.8}, CLAIM_TEXT)
    nli = ShortNLI({"m1": "supports", "m2": "supports"}, REAL_CHECKPOINT_MAP)
    result = getattr(fc, "_original_verify_claim", fc.verify_claim)(
        CLAIM_TEXT,
        retriever=lambda c: [_ev("m1"), _ev("m2")],
        embedder=embedder,
        nli_model=nli,
        label_map=REAL_CHECKPOINT_MAP,
    )
    stances = {e["title"]: e["stance"] for e in result["evidence"]}
    assert stances["m1"] == "supports"
    assert stances["m2"] == "neutral"
    # One support among two relevant items with zero contradictions is a
    # majority, so the verdict still resolves as SUPPORTED.
    assert result["result"] == "SUPPORTED"


# ─── decisive-stance confidence rules ───────────────────────────────────────

def test_lone_weak_contradiction_does_not_decide():
    # Regression for the adjacent-topic false contradiction: one low-margin
    # 'contradicts' among several relevant neutral items must stay UNVERIFIED.
    result, _ = _run(
        evidence=[_ev("adjacent"), _ev("onTopic")],
        sims={"adjacent": 0.63, "onTopic": 0.60},
        stances={"adjacent": "contradicts", "onTopic": "neutral"},
        win=0.55,
    )
    assert result["result"] == "UNVERIFIED"
    assert result["confidence"] is None


def test_two_contradictions_decide_without_confidence_gates():
    result, _ = _run(
        evidence=[_ev("c1"), _ev("c2"), _ev("n1")],
        sims={"c1": 0.8, "c2": 0.7, "n1": 0.6},
        stances={"c1": "contradicts", "c2": "contradicts", "n1": "neutral"},
        win=0.55,
    )
    assert result["result"] == "CONTRADICTED"


def test_lone_high_confidence_contradiction_decides():
    result, _ = _run(
        evidence=[_ev("only-contra")],
        sims={"only-contra": 0.85},
        stances={"only-contra": "contradicts"},
        win=0.97,
    )
    assert result["result"] == "CONTRADICTED"


def test_lone_weak_entailment_requires_confidence_when_not_alone():
    result, _ = _run(
        evidence=[_ev("weak-support"), _ev("neutral-mate")],
        sims={"weak-support": 0.8, "neutral-mate": 0.7},
        stances={"weak-support": "supports", "neutral-mate": "neutral"},
        win=0.55,
    )
    assert result["result"] == "UNVERIFIED"


def test_lone_confident_entailment_decides_among_neutrals():
    result, _ = _run(
        evidence=[_ev("strong-support"), _ev("neutral-mate")],
        sims={"strong-support": 0.8, "neutral-mate": 0.7},
        stances={"strong-support": "supports", "neutral-mate": "neutral"},
        win=0.90,
    )
    assert result["result"] == "SUPPORTED"


def test_softmax3_preserves_probability_rows_and_softmaxes_logits():
    # Probability rows must pass through (winners keep their mass); raw
    # logits must be softmaxed. Re-softmaxing probability rows previously
    # compressed 0.90 winners to ~0.54 and silently dropped every verdict.
    probs = fc._softmax3([0.05, 0.90, 0.05])
    assert abs(probs[1] - 0.90) < 1e-6
    logits = fc._softmax3([-2.3, 0.09, 2.6])
    assert logits[2] == max(logits)
    assert abs(sum(logits) - 1.0) < 1e-6
