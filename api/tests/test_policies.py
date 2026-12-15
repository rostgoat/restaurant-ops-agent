"""
Tests for policy chunking, the fake embedder, and the agent's use of policy
search, with retrieval scripted. The scoped vector search itself is covered
against a real database in test_postgres.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from anthropic.types import ToolUseBlock

from app.agent import Settings, answer
from app.policies import FakeEmbedder, Hit, parse_document, read_corpus, read_policies
from app.policies.search import as_vector, fuse, hits_payload, ranked, shown_by

from .fakes import FakeClient, FakeRunner, reply, text

POLICIES = Path(__file__).resolve().parents[2] / "data" / "policies"
CORPUS = Path(__file__).resolve().parents[2] / "data" / "corpus"


def search_policy(query, id="toolu_1"):
    return ToolUseBlock(type="tool_use", id=id, name="search_policy", input={"query": query})


class FakeSearch:
    def __init__(self, hits):
        self.hits = hits
        self.calls = []

    def search(self, merchant_id, query, *, limit, own_places):
        self.calls.append((merchant_id, query, limit))

        return self.hits[: limit + own_places]


def ask(question, client, policies, settings=None):
    return answer(
        question,
        1,
        client=client,
        runner=FakeRunner(),
        policies=policies,
        settings=settings or Settings(),
    )


# ------------------------------------------------------------ chunking


def test_a_document_splits_into_its_sections():
    markdown = (
        "# House Policy\n\n## 1. Scope\n\nIntro.\n\n## 2. Comps\n\nUp to $25.\n\n"
        "## 3. Refunds\n\nWithin 7 days.\n"
    )
    chunks = parse_document(1, "house", markdown)
    assert [(c.document, c.section, c.body) for c in chunks] == [
        ("House Policy", "1. Scope", "Intro."),
        ("House Policy", "2. Comps", "Up to $25."),
        ("House Policy", "3. Refunds", "Within 7 days."),
    ]
    chunks = chunks[1:]
    assert chunks[0].label == "House Policy §2, Comps"
    assert chunks[0].text.startswith("House Policy §2, Comps\n")


def test_the_real_policies_read_cleanly():
    chunks = read_policies(POLICIES)
    by_merchant = {m: [c for c in chunks if c.merchant_id == m] for m in (1, 2)}
    assert {c.document for c in by_merchant[1]} == {
        "House Policy",
        "Marketplace Terms",
        "Customer Messaging Policy",
        "Definitions",
    }
    assert {c.document for c in by_merchant[2]} == {
        "House Policy",
        "Online Ordering and Loyalty Policy",
        "Customer Messaging Policy",
        "Definitions",
    }
    assert all(c.label.split(" §")[1][0].isdigit() for c in chunks)
    assert all(c.body for c in chunks)
    assert len({c.label for c in by_merchant[1]}) == len(by_merchant[1])


def test_section_numbers_of_every_shape_make_a_label():
    def label(heading):
        return parse_document(None, "x", f"# Doc\n\n## {heading}\n\nText.\n")[0].label

    assert label("2. Comps") == "Doc §2, Comps"
    assert label("785.1 Introductory statement") == "Doc §785.1, Introductory statement"
    assert label("3-501.16 Hot and Cold Holding") == "Doc §3-501.16, Hot and Cold Holding"
    assert label("210.110/2 Definitions (part 2)") == "Doc §210.110/2, Definitions (part 2)"
    assert label("64.1200(a) Delivery (a)") == "Doc §64.1200(a), Delivery (a)"


def test_the_corpus_reads_as_shared_sections():
    chunks = read_corpus(CORPUS)
    assert len(chunks) > 900
    assert all(c.merchant_id is None for c in chunks)
    assert all(c.body for c in chunks)
    assert len({c.label for c in chunks}) == len(chunks)
    assert any(c.label.startswith("FDA Food Code 2022 §3-501.16") for c in chunks)


# ------------------------------------------------------------ embedding


def test_the_fake_embedder_is_deterministic_and_unit_length():
    e = FakeEmbedder()
    a, b = e.embed(["comp limit for a manager", "comp limit for a manager"])
    assert a == b
    assert math.isclose(math.sqrt(sum(x * x for x in a)), 1.0, rel_tol=1e-9)


def test_similar_wording_scores_higher_than_unrelated():
    e = FakeEmbedder()
    q, near, far = e.embed(
        ["manager comp limit", "a manager may comp up to $25", "quiet hours for texts"]
    )
    dot = lambda u, v: sum(x * y for x, y in zip(u, v, strict=True))  # noqa: E731
    assert dot(q, near) > dot(q, far)


def test_vectors_serialise_for_postgres():
    assert as_vector([0.5, 1.0]) == "[0.5,1.0]"


def test_hits_payload_marks_what_was_used_and_why():
    hits = [
        Hit("House Policy §2, Comps", "…", 0.52),
        Hit("House Policy §3, Refunds", "…", 0.21),
        Hit("Online Ordering and Loyalty Policy §2, Delivery Marketplaces", "…", 0.36, word_rank=1),
        Hit("House Policy §5, Online Orders", "…", 0.30, word_rank=2),
    ]
    payload = hits_payload(hits, 0.5)
    assert [h["shown_by"] for h in payload["hits"]] == ["meaning", None, "words", None]
    assert [h["used"] for h in payload["hits"]] == [True, False, True, False]
    assert shown_by(Hit("x", "…", 0.6, word_rank=1), 0.5) == "both"


def test_the_best_word_match_surfaces_under_the_threshold():
    rows = [
        ("House Policy", "5. Online Orders", "Square Online pickup orders.", 0.43, 0.0, True),
        ("House Policy", "3. Refunds", "Refunds within 7 days.", 0.40, 0.0, True),
        ("Online Ordering and Loyalty Policy", "2. Delivery Marketplaces", "No", 0.36, 0.1, True),
        ("House Policy", "1. Scope", "Who this applies to.", 0.33, 0.0, True),
    ]
    hits = fuse(rows, limit=4)
    assert hits[0].label == "Online Ordering and Loyalty Policy §2, Delivery Marketplaces"
    assert hits[0].word_rank == 1
    assert [h.word_rank for h in hits[1:]] == [None, None, None]


def public(n, meaning, words):
    return ("Square Support Center", f"{n}. Article {n}", "A long article.", meaning, words, False)


def test_the_owners_closest_sections_are_added_to_the_overall_ranking():
    rows = [
        public(1, 0.60, 9.0),
        public(2, 0.58, 8.0),
        public(3, 0.56, 7.0),
        public(4, 0.54, 6.0),
        ("House Policy", "4. Discounts", "10% for students.", 0.62, 0.5, True),
        ("House Policy", "5. Staff Meals", "One meal a shift.", 0.45, 0.0, True),
        ("House Policy", "6. Catering", "A deposit of 30%.", 0.20, 0.0, True),
    ]

    hits = ranked(rows, limit=2, own_places=2)

    assert [h.label for h in hits[:2]] == [
        "Square Support Center §1, Article 1",
        "Square Support Center §2, Article 2",
    ]
    assert [(h.label, h.own_place) for h in hits[2:]] == [
        ("House Policy §4, Discounts", True),
        ("House Policy §5, Staff Meals", True),
    ]


def test_an_owners_section_already_in_the_overall_ranking_is_not_repeated():
    rows = [
        ("House Policy", "4. Discounts", "10% for students.", 0.70, 9.0, True),
        public(1, 0.60, 8.0),
        ("House Policy", "5. Staff Meals", "One meal a shift.", 0.45, 0.0, True),
    ]

    hits = ranked(rows, limit=2, own_places=2)

    assert [h.label for h in hits].count("House Policy §4, Discounts") == 1
    assert hits[-1].label == "House Policy §5, Staff Meals" and hits[-1].own_place


def test_an_own_place_is_shown_only_above_the_threshold():
    close = Hit("House Policy §4, Discounts", "…", 0.62, own_place=True)
    far = Hit("House Policy §6, Catering", "…", 0.20, own_place=True)

    assert shown_by(close, 0.40) == "own"
    assert shown_by(far, 0.40) is None


def test_a_word_match_is_shown_to_the_model_and_cited():
    client = FakeClient(
        reply(search_policy("DoorDash dispute deadline")),
        reply(
            text(
                "Ridgeline is not on DoorDash "
                "[Online Ordering and Loyalty Policy §2, Delivery Marketplaces]."
            )
        ),
    )
    search = FakeSearch(
        [
            Hit("House Policy §5, Online Orders", "Square Online pickup orders.", 0.43),
            Hit(
                "Online Ordering and Loyalty Policy §2, Delivery Marketplaces",
                "Not on DoorDash.",
                0.36,
                word_rank=1,
            ),
        ]
    )
    trace = ask("q", client, search, Settings(retrieval_threshold=0.40))
    retrieve = next(s for s in trace.steps if s.name == "retrieve")
    assert retrieve.outcome == "2 sections"
    assert [h["shown_by"] for h in retrieve.detail["hits"]] == ["meaning", "words"]
    assert trace.status == "answered"
    assert next(s for s in trace.steps if s.name == "citations").outcome == "passed"


def test_a_policy_question_retrieves_then_answers_with_a_checked_citation():
    hits = [
        Hit("House Policy §2, Comps", "A manager may comp up to $25.", 0.61),
        Hit("House Policy §3, Refunds", "…", 0.12),
    ]
    client = FakeClient(
        reply(search_policy("manager comp limit")),
        reply(text("A manager may comp up to $25 on one ticket [House Policy §2, Comps].")),
    )
    search = FakeSearch(hits)

    trace = ask("can my manager comp a $40 meal?", client, search)

    assert trace.status == "answered"
    assert [(s.actor, s.name, s.outcome) for s in trace.steps] == [
        ("model", "search_policy", "proposed"),
        ("code", "retrieve", "1 section"),
        ("model", "answer", "answered"),
        ("code", "citations", "passed"),
    ]
    assert search.calls == [(1, "manager comp limit", 4)]
    retrieve = trace.steps[1].detail
    assert retrieve["hits"][0] == {
        "label": "House Policy §2, Comps",
        "score": 0.61,
        "word_rank": None,
        "used": True,
        "shown_by": "meaning",
    }
    assert retrieve["hits"][1]["used"] is False
    sent = json.loads(client.requests[1]["messages"][2]["content"][0]["content"])
    assert sent == {
        "sections": [{"label": "House Policy §2, Comps", "text": "A manager may comp up to $25."}]
    }


def test_citing_a_section_that_was_not_retrieved_fails_the_check():
    client = FakeClient(
        reply(search_policy("comp limit")),
        reply(
            text(
                "Up to $25 [House Policy §2, Comps], and refunds within 7 days "
                "[House Policy §3, Refunds]."
            )
        ),
    )
    search = FakeSearch([Hit("House Policy §2, Comps", "…", 0.61)])

    trace = ask("comp limit?", client, search)

    assert trace.status == "answered"
    check = trace.steps[-1]
    assert (check.name, check.outcome) == ("citations", "failed")
    assert check.detail["not_retrieved"] == ["House Policy §3, Refunds"]


TIP_POOLING = (
    "29 CFR Part 531, Wage Payments Under the Fair Labor Standards Act of 1938 §531.54, Tip pooling"
)


def citations_step(answer_text, *labels):
    client = FakeClient(reply(search_policy("q")), reply(text(answer_text)))
    trace = ask("q", client, FakeSearch([Hit(label, "…", 0.61) for label in labels]))

    return next(s for s in trace.steps if s.name == "citations")


def test_a_trimmed_document_name_counts_as_the_one_section_it_points_at():
    written = "29 CFR Part 531 §531.54, Tip pooling"

    check = citations_step(f"Yes [{written}].", TIP_POOLING, "House Policy §2, Comps")

    assert check.outcome == "passed"
    assert check.detail["cited"] == [TIP_POOLING]
    assert check.detail["read_as"] == {written: TIP_POOLING}


def test_a_reworded_title_or_a_straight_apostrophe_still_names_its_section():
    close_of_day = "Square Support Center §6594, Run your restaurant’s close of day report"
    refunds = "DoorDash Storefront Merchant Terms §2, PAYMENT AND REFUNDS"
    answer_text = (
        "Yes [Square Support Center §6594, Run your restaurant's close of day report] "
        "and [DoorDash Storefront Merchant Terms §2, PAYMENTS AND REFUNDS]."
    )

    check = citations_step(answer_text, close_of_day, refunds)

    assert check.outcome == "passed"
    assert check.detail["cited"] == sorted([close_of_day, refunds])


def test_a_short_label_that_fits_two_shown_sections_fails_the_check():
    check = citations_step(
        "Yes [§5].", "House Policy §5, Staff Meals", "Customer Messaging Policy §5, Offers"
    )

    assert check.outcome == "failed"
    assert check.detail["not_retrieved"] == ["§5"]
    assert check.detail["read_as"] == {}


def test_a_semicolon_inside_a_section_title_does_not_split_the_label():
    kickbacks = "29 CFR Part 531 §531.35, “Free and clear” payment; “kickbacks.”"
    comps = "House Policy §2, Comps"

    alone = citations_step(f"No [{kickbacks}].", kickbacks)
    assert alone.outcome == "passed" and alone.detail["cited"] == [kickbacks]

    both = citations_step(f"No [{comps}; {kickbacks}].", comps, kickbacks)
    assert both.outcome == "passed" and both.detail["cited"] == sorted([comps, kickbacks])


def test_a_label_from_another_document_is_not_matched_by_its_number():
    check = citations_step("Yes [Marketplace Terms §2, Commission].", "House Policy §2, Comps")

    assert check.outcome == "failed"
    assert check.detail["not_retrieved"] == ["Marketplace Terms §2, Commission"]


def test_using_policy_without_citing_fails_the_check():
    client = FakeClient(reply(search_policy("comp limit")), reply(text("Up to $25.")))

    trace = ask("comp limit?", client, FakeSearch([Hit("House Policy §2, Comps", "…", 0.61)]))

    assert trace.steps[-1].outcome == "failed"
    assert "nothing was cited" in trace.steps[-1].detail["reason"]


def test_nothing_above_threshold_is_said_so_and_not_cited():
    client = FakeClient(
        reply(search_policy("health inspection rules")),
        reply(text("Your policies do not cover health inspections.")),
    )
    search = FakeSearch([Hit("House Policy §7, Allergies", "…", 0.18)])

    trace = ask("what is the health inspection rule?", client, search)

    assert trace.steps[1].outcome == "nothing above threshold"
    result = client.requests[1]["messages"][2]["content"][0]
    assert "matches closely enough" in result["content"]
    assert "is_error" not in result
    assert trace.steps[-1].name == "citations"
    assert trace.steps[-1].outcome == "passed"


def test_citing_when_nothing_was_retrieved_fails_the_check():
    client = FakeClient(
        reply(search_policy("q")), reply(text("You must do X [House Policy §2, Comps]."))
    )

    trace = ask("q", client, FakeSearch([Hit("House Policy §7, Allergies", "…", 0.18)]))

    assert trace.steps[-1].outcome == "failed"
    assert "nothing was retrieved" in trace.steps[-1].detail["reason"]


def test_the_threshold_is_a_setting():
    client = FakeClient(reply(search_policy("q")), reply(text("ok [House Policy §2, Comps].")))
    search = FakeSearch([Hit("House Policy §2, Comps", "…", 0.25)])

    trace = ask("q", client, search, Settings(retrieval_threshold=0.2, retrieval_limit=2))

    assert trace.steps[1].outcome == "1 section"
    assert search.calls[0][2] == 2


def test_without_a_search_backend_the_tool_reports_unavailable():
    client = FakeClient(reply(search_policy("q")), reply(text("I cannot look that up right now.")))

    trace = ask("q", client, None)

    assert trace.steps[1].outcome == "unavailable"
    assert trace.retries == 1
    assert trace.status == "answered"


def test_a_data_question_never_runs_the_citation_check():
    client = FakeClient(reply(text("Hello.")))
    trace = ask("hi", client, FakeSearch([]))
    assert [s.name for s in trace.steps] == ["answer"]


def test_two_sections_in_one_bracket_are_two_citations():
    client = FakeClient(
        reply(search_policy("q")),
        reply(text("Yes [House Policy §2, Comps; House Policy §3, Refunds].")),
    )
    search = FakeSearch(
        [Hit("House Policy §2, Comps", "…", 0.61), Hit("House Policy §3, Refunds", "…", 0.6)]
    )
    trace = ask("q", client, search)
    check = next(s for s in trace.steps if s.name == "citations")
    assert check.outcome == "passed"
    assert check.detail["cited"] == ["House Policy §2, Comps", "House Policy §3, Refunds"]
