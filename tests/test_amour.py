# Tests for AMOUR. They use NO internet and NO API calls, so they are free and fast.
from datetime import datetime, timedelta

import memory
from checker import is_weak, filter_sources
from writer import remove_duplicates, write_report
from watcher import is_due
from agent_graph import decide_next


def test_weak_sites_are_detected():
    assert is_weak("https://www.facebook.com/somepage")
    assert not is_weak("https://www.saddar.com.pk/blog")


def test_checker_removes_social_media():
    sources = [{"url": "https://instagram.com/a"}, {"url": "https://ibisworld.com/b"}]
    assert filter_sources(sources) == [{"url": "https://ibisworld.com/b"}]


def test_duplicates_are_removed():
    sources = [{"url": "https://a.com"}, {"url": "https://a.com"}, {"url": "https://b.com"}]
    assert len(remove_duplicates(sources)) == 2


def test_no_sources_gives_clear_message():
    assert "could not find" in write_report("anything", [])


def test_agent_searches_again_when_sources_are_few():
    assert decide_next({"sources": [1, 2], "rounds": 1}) == "replan"


def test_agent_stops_after_max_rounds():
    assert decide_next({"sources": [1, 2], "rounds": 2}) == "write"


def test_agent_writes_when_enough_sources():
    assert decide_next({"sources": list(range(6)), "rounds": 1}) == "write"


def test_watch_is_due_after_7_days():
    old = (datetime.now() - timedelta(days=8)).strftime("%Y-%m-%d %H:%M")
    new = datetime.now().strftime("%Y-%m-%d %H:%M")
    assert is_due(old)
    assert not is_due(new)


def test_memory_saves_and_reads(tmp_path):
    memory.DB_FILE = str(tmp_path / "test.db")   # a temporary database, not your real one
    memory.save_research("test goal", "test report")
    rows = memory.list_research()
    assert rows[0][1] == "test goal"
    assert memory.get_report(rows[0][0]) == "test report"


def test_smart_memory_finds_similar_research(tmp_path):
    # Uses Chroma's free local model (downloaded once, about 80 MB). No API calls.
    import semantic
    semantic.CHROMA_PATH = str(tmp_path / "chroma")
    semantic.remember(1, "wholesale suppliers of phone cases in Pakistan", "Hall Road Lahore ...")
    semantic.remember(2, "skincare content ideas for TikTok", "Morning routine videos ...")
    related = semantic.find_related("mobile covers wholesale Karachi")
    assert related[0][1] == "wholesale suppliers of phone cases in Pakistan"


def test_team_renumbers_citations():
    from team_graph import renumber
    assert renumber("Demand is high [1, 2]. Prices [3].", 4) == "Demand is high [5, 6]. Prices [7]."


def test_critic_keeps_sources_list_apart():
    from critic import split_report
    body, sources = split_report("Report text [1].\n\nSources:\n[1] A - https://a.com\n")
    assert body == "Report text [1]."
    assert "https://a.com" in sources


def test_word_and_pdf_export():
    from export import make_docx, make_pdf
    report = "### Market\n* **Demand** is high [1].\n\nSources:\n[1] A - https://a.com\n"
    sources = [{"title": "A", "url": "https://a.com"}]
    assert make_docx("goal", report, sources)[:2] == b"PK"      # .docx files are zip files
    assert make_pdf("goal", report, sources)[:4] == b"%PDF"


def test_chat_finds_the_right_paragraph(tmp_path):
    import semantic
    semantic.CHROMA_PATH = str(tmp_path / "chroma")
    semantic.remember_chunks(1, "phone cases", "Hall Road in Lahore has many mobile cover wholesalers.\n"
                                              "TikTok morning skincare routines get the most views.")
    best_text, best_goal = semantic.search_chunks("where are wholesale phone cover shops?", 1)[0]
    assert "Hall Road" in best_text


def test_calculator_tool_does_safe_maths():
    from tools import calculator
    assert calculator.invoke({"expression": "(600-450)/600*100"}) == "25.0"
    assert "error" in calculator.invoke({"expression": "__import__('os')"}).lower()


def test_tool_agent_turns_urls_into_numbers():
    from langchain_core.messages import AIMessage, ToolMessage
    from tool_graph import finalize_node
    messages = [ToolMessage("URL: https://a.com/x\nTITLE: Site A\nTEXT: ...", tool_call_id="1"),
                AIMessage("Fact one [https://a.com/x]. Fact two [https://a.com/x]. Bad [https://facebook.com/p].")]
    result = finalize_node({"messages": messages})
    assert result["report"].startswith("Fact one [1]. Fact two [1]. Bad .")
    assert result["sources"][0]["title"] == "Site A"


def test_first_weekly_check_has_nothing_to_compare():
    from changes import describe_changes, source_urls
    assert source_urls("Text\n\nSources:\n[1] A - https://a.com\n") == {"https://a.com"}
    assert describe_changes("goal", "", "new report").startswith("First check")


def test_planner_gets_past_knowledge(tmp_path):
    import semantic
    semantic.CHROMA_PATH = str(tmp_path / "chroma")
    semantic.remember(1, "wholesale suppliers of phone cases in Pakistan",
                      "Hall Road in Lahore has many mobile cover wholesalers [1].\n\nSources:\n")
    known = semantic.past_knowledge("phone case wholesalers in Lahore")
    assert "Hall Road" in known
    assert semantic.past_knowledge("solar panels in Germany") == ""


def test_prices_are_found_in_text():
    from prices import find_prices
    found = find_prices("* Silicone cases cost Rs 450 per piece [1].\nBudget 2 lakh rupees.\nFee is $3.22.")
    assert [(p["amount"], p["currency"]) for p in found] == [(450, "PKR"), (200000, "PKR"), (3.22, "USD")]
    assert found[0]["item"] == "Silicone cases cost"


def test_price_history_over_time(tmp_path):
    import memory, prices
    memory.DB_FILE = str(tmp_path / "test.db")
    prices.record_prices(1, "phone cases", "Cases Rs 400. Covers Rs 600.", when="2026-12-01 10:00")
    prices.record_prices(2, "phone cases", "Cases Rs 500. Covers Rs 700.", when="2026-12-08 10:00")
    history = prices.price_history("phone cases")
    assert [h["typical"] for h in history] == [500, 600]


def test_fact_checker_spots_unsupported_claim():
    from factcheck import check_report
    report = ("Silicone cases sell for Rs 450 per piece on Hall Road [1].\n"
              "Solar panels are the best product to import [1].\n\nSources:\n")
    sources = [{"content": "Wholesale silicone phone cases sell for Rs 450 per piece on Hall Road, Lahore."}]
    result = check_report(report, sources)
    assert [c["supported"] for c in result["claims"]] == [True, False]
    assert result["confidence"] == 50
