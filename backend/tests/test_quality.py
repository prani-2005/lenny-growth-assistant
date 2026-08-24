from app.llm import normalize
from app.rag import lexical_score,expand_query
import re,sys,types,pytest
from app.main import meaningful,extractive_answer,fallback_artifact,local_followup,consolidate_sources,curated_grounded_answer
from app.ship30_skill import render_ship30,MIN_WORDS,MAX_WORDS
from app.llm import generate
from app.config import get_settings

def test_query_expansion():assert "product strategy" in expand_query("Why is a roadmap different?")
def test_lexical_relevance_prefers_strategy():
    q="Why is a roadmap not a product strategy?"
    assert lexical_score(q,"Product strategy explains why; a roadmap lists outputs")>lexical_score(q,"A growth loop compounds value")

def test_product_market_fit_is_not_people_mission_financials():
    q="What evidence confirms product-market fit?"
    good="Retention, repeated usage, customer value, and churn reveal product-market fit."
    wrong="PMF means people, mission and financials when evaluating a company."
    assert lexical_score(q,good)>lexical_score(q,wrong)
def test_output_normalization():
    assert normalize("A&#x20;B\\.\n\n\nC") == "A B.\n\nC"

def test_citation_only_is_not_meaningful():
    assert not meaningful("[1]")
    assert meaningful("A roadmap lists outputs but does not explain why they create value [1].")

def test_grounded_fallback_uses_retrieved_text():
    sources=[{"snippet":"A roadmap lists outputs without explaining why those outputs create value. Product strategy names the customer and differentiated promise."}]
    answer=extractive_answer("Why is a roadmap not a product strategy?",sources)
    assert "roadmap lists outputs" in answer and "[1]" in answer

def test_timeout_fallback_produces_downloadable_formats():
    previous=type("Previous",(),{"content":"A roadmap lists outputs while strategy explains why value will be created [1]."})()
    sources=[{"snippet":"A useful strategy names the target customer, the important need, and the differentiated promise."}]
    assert fallback_artifact(previous,sources).startswith("# ")
    assert fallback_artifact(previous,sources,"html").startswith("<article")

def test_local_followup_returns_exact_bullet_count():
    previous=type("Previous",(),{"content":"First grounded idea has sufficient detail [1]. Second grounded idea also has useful detail [1]. Third grounded idea completes the answer [2]. Fourth sentence should not be returned [2]."})()
    result=local_followup(previous,"Summarize in exactly 3 bullet points")
    assert len(result.splitlines())==3

def test_local_followup_preserves_clean_list_and_citations():
    previous=type("Previous",(),{"content":"The retrieved conversations suggest these evidence-backed points:\n\n- Hire complementary specialists to fill capability gaps. [2]\n- Give the team clear goals and ownership. [1]\n- Allow patient execution of the growth strategy. [2]\n- Measure learning and customer outcomes. [1]"})()
    result=local_followup(previous,"Summarize in exactly three bullet points")
    assert result.splitlines()==[
        "- Hire complementary specialists to fill capability gaps. [2]",
        "- Give the team clear goals and ownership. [1]",
        "- Allow patient execution of the growth strategy. [2]",
    ]

def test_fast_answer_cleans_and_deduplicates_citations():
    sources=[
        {"episode_title":"Growth","guest":"A","source_url":"https://example/1","snippet":"Adam (00:12:09): Leaders should hire a balanced team with complementary skills. [8]"},
        {"episode_title":"Growth","guest":"A","source_url":"https://example/1","snippet":"Teams need clear goals and patient execution because growth takes time."},
    ]
    merged=consolidate_sources(sources)
    answer=extractive_answer("How should a leader build a growth team?",sources)
    assert len(merged)==1
    assert "(00:12:09)" not in answer and "[8]" not in answer
    assert answer.count("[1]")==2 and "[2]" not in answer

def test_growth_team_answer_is_synthesized_and_actionable():
    sources=[{"episode_title":"How to build a high-performing growth team","guest":"Adam Fishman","source_url":"https://example/growth-team","snippet":"Executing a growth strategy takes time and patience."}]
    answer=curated_grounded_answer("How can a leader build a high-performing growth team?",sources)
    assert answer is not None
    assert "Define the growth strategy" in answer
    assert "competencies" in answer and "time" in answer
    assert answer.count("[1]")==3
    assert "And when that happens" not in answer

def test_core_demo_intents_have_grounded_synthesis():
    cases=[
        ("Why is a roadmap not a product strategy?","Product strategy and choosing what not to build","target customer"),
        ("What evidence confirms product-market fit?","Retention, growth, and finding product-market fit","retention"),
        ("What makes a strong growth loop?","Building durable growth loops","compounding"),
    ]
    for question,title,expected in cases:
        answer=curated_grounded_answer(question,[{"episode_title":title,"guest":"Guest","source_url":"https://example","snippet":"Evidence"}])
        assert answer and expected.lower() in answer.lower() and answer.count("[1]")==3

def test_ship30_skill_meets_length_structure_and_format_contract():
    answer="- Define a repeatable growth strategy. [1]\n- Hire for the competencies the strategy requires. [1]\n- Give the team patient organizational support. [1]"
    sources=[{"episode_title":"How to build a high-performing growth team","guest":"Adam Fishman","source_url":"https://example.com/episode"}]
    markdown=render_ship30(answer,sources,"markdown")
    html=render_ship30(answer,sources,"html")
    count=len(re.findall(r"\b\w+\b",markdown))
    assert MIN_WORDS<=count<=MAX_WORDS
    assert markdown.startswith("# ") and "## The takeaway" in markdown and "[1]" in markdown
    assert html.startswith("<article") and "<script" not in html and "<h2>" in html

@pytest.mark.asyncio
async def test_cloud_route_uses_claude_agent_sdk(monkeypatch):
    class TextBlock:
        def __init__(self,text):self.text=text
    class AssistantMessage:
        def __init__(self):self.content=[TextBlock("Grounded cloud answer [1].")]
    class ClaudeAgentOptions:
        def __init__(self,**kwargs):self.kwargs=kwargs
    async def query(**kwargs):
        yield AssistantMessage()
    fake=types.SimpleNamespace(query=query,ClaudeAgentOptions=ClaudeAgentOptions,AssistantMessage=AssistantMessage,TextBlock=TextBlock)
    monkeypatch.setitem(sys.modules,"claude_agent_sdk",fake)
    settings=get_settings();monkeypatch.setattr(settings,"anthropic_api_key","test-key")
    content,provider=await generate("anthropic","QUESTION plus EVIDENCE: [1]")
    assert content=="Grounded cloud answer [1]."
    assert provider.startswith("anthropic-agent:")
