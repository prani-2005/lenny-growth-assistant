import html,re,httpx
from .config import get_settings

SYSTEM="""You are the Lenny Growth Assistant, a strictly grounded research assistant.
Use only the supplied EVIDENCE and relevant conversation context. Do not add general knowledge, examples, facts, or channel details that do not appear in EVIDENCE.
Answer the exact question directly, avoid repetition, and cite each substantive claim with [1], [2], etc.
Use only citation numbers present in EVIDENCE. If evidence is insufficient, reply exactly: The indexed Lenny's Podcast transcripts do not provide enough information to answer this question.
Do not add a sources section; sources are rendered separately by the product."""
ESSAY_RULES="""The supplied previous answer and evidence have already passed retrieval. Transform them instead of refusing. Create a Ship 30 for 30 style essay from the grounded material: compelling title and hook; one central idea; short paragraphs; clear headings; selective bullets and bold emphasis; concrete transcript-grounded takeaways; final action step; preserve valid [n] citations. Never invent claims or sources. Prefer a shorter faithful artifact over repetition or unsupported detail."""
class ProviderError(RuntimeError):pass
def normalize(value:str):
    value=html.unescape(value).replace("\\*","*").replace("\\.",".")
    return re.sub(r"\n{3,}","\n\n",value).strip()
async def generate(provider:str,prompt:str,history:list[dict]|None=None,purpose:str="chat"):
    s=get_settings();history=history or [];system=SYSTEM+("\n\n"+ESSAY_RULES if purpose=="essay" else "")
    # Keep local generation bounded for CPU-only and 4 GB laptop-GPU setups.
    max_predict=760 if purpose=="essay" else 420
    if provider=="ollama":
        try:
            timeout=httpx.Timeout(900.0,connect=30.0)
            async with httpx.AsyncClient(timeout=timeout) as c:
                r=await c.post(f"{s.ollama_base_url}/api/chat",json={"model":s.ollama_model,"stream":False,"messages":[{"role":"system","content":system},*history,{"role":"user","content":prompt}],"options":{"num_predict":max_predict,"temperature":.15,"num_ctx":8192}});r.raise_for_status();return normalize(r.json()["message"]["content"]),f"ollama:{s.ollama_model}"
        except Exception as e:
            if s.demo_mode:return demo_answer(prompt),"demo:grounded"
            raise ProviderError(f"Ollama request failed ({type(e).__name__}): {e}")
    if not s.anthropic_api_key:raise ProviderError("ANTHROPIC_API_KEY is not configured")
    try:
        from claude_agent_sdk import query,ClaudeAgentOptions,AssistantMessage,TextBlock
        output=[];options=ClaudeAgentOptions(model=s.anthropic_model,system_prompt=system,max_turns=1,disallowed_tools=["Bash","Read","Write","Edit","WebFetch","WebSearch","Glob","Grep"])
        async for event in query(prompt=prompt,options=options):
            if isinstance(event,AssistantMessage):output.extend(block.text for block in event.content if isinstance(block,TextBlock))
        if not output:raise RuntimeError("Agent returned no text")
        return normalize("".join(output)),f"anthropic-agent:{s.anthropic_model}"
    except Exception as e:raise ProviderError(f"Claude request failed ({type(e).__name__}): {e}")
def demo_answer(prompt:str):
    if "EVIDENCE:" not in prompt:return "The indexed Lenny's Podcast transcripts do not provide enough information to answer this question."
    return "This is a deterministic setup response. Disable DEMO_MODE to evaluate grounded model quality [1]."
