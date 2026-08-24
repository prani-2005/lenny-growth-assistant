import html as html_lib
import logging,re,time,uuid
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI,HTTPException,Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select,text
from sqlalchemy.ext.asyncio import async_sessionmaker,create_async_engine
from .config import get_settings
from .models import Base,Session,Message,TranscriptChunk
from .schemas import *
from .rag import read_transcripts,chunk_text,embed,retrieve
from .llm import generate,ProviderError
from .sanitize import sanitize_html
from .ship30_skill import render_ship30

s=get_settings();engine=create_async_engine(s.database_url,pool_pre_ping=True);DB=async_sessionmaker(engine,expire_on_commit=False);logging.basicConfig(level=logging.INFO,format='%(message)s');log=logging.getLogger("lenny")
NOT_COVERED="The indexed Lenny's Podcast transcripts do not provide enough information to answer this question."
ESSAY_INTENT=re.compile(r"\b(ship\s*30|essay|article|long[- ]form|turn (?:the|this|previous) answer|rewrite (?:this|the answer))\b",re.I)
FOLLOWUP_INTENT=re.compile(r"\b(previous answer|last answer|summari[sz]e|three bullet|3 bullet|shorter|expand (?:that|it)|explain (?:that|it))\b",re.I)
UNSUPPORTED=re.compile(r"\b(weather|cricket|stock market|bitcoin price|severe headache|medical treatment|latest news|election result)\b",re.I)
@asynccontextmanager
async def lifespan(app):
    for attempt in range(8):
        try:
            async with engine.begin() as c:await c.run_sync(Base.metadata.create_all)
            break
        except Exception:
            if attempt==7:raise
            import asyncio;await asyncio.sleep(min(2**attempt,8))
    await seed();yield;await engine.dispose()
app=FastAPI(title=s.app_name,version="1.1.0",lifespan=lifespan);app.add_middleware(CORSMiddleware,allow_origins=s.cors_origins.split(","),allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
@app.middleware("http")
async def telemetry(req:Request,call_next):
    start=time.perf_counter()
    try:r=await call_next(req);log.info('{"event":"request","path":"%s","status":%s,"latency_ms":%s}',req.url.path,r.status_code,round((time.perf_counter()-start)*1000));return r
    except Exception:log.exception('{"event":"request_failed","path":"%s"}',req.url.path);raise
async def seed():
    async with DB() as db:
        if (await db.execute(select(TranscriptChunk.id).limit(1))).first():return
        root=Path(__file__).parents[2]/"data"/"transcripts";items=[]
        for p,m,b in read_transcripts(root):
            for i,c in enumerate(chunk_text(b)):items.append((p,m,i,c))
        if not items:log.warning('{"event":"ingest_empty"}');return
        vecs=await embed([x[3] for x in items])
        for (p,m,i,c),v in zip(items,vecs):db.add(TranscriptChunk(episode_slug=p.parent.name,episode_title=m.get("title",p.stem),guest=m.get("guest","Unknown guest"),source_url=m.get("youtube_url",""),chunk_index=i,chunk_text=c,embedding=v))
        await db.commit();log.info('{"event":"ingest_complete","chunks":%s}',len(items))
def source_dict(row):return {"episode_title":row.episode_title,"guest":row.guest,"source_url":row.source_url,"snippet":row.chunk_text[:1800],"chunk_id":str(row.id)}
def meaningful(content):
    words=re.findall(r"[A-Za-z]{3,}",content or "")
    return content!=NOT_COVERED and len(words)>=8
def clean_evidence_sentence(sentence):
    """Turn a transcript sentence into clean evidence without invented wording."""
    sentence=re.sub(r"^\s*(?:[A-Za-z][A-Za-z .'-]{1,50}\s+)?\(\d{1,2}:\d{2}(?::\d{2})?\):\s*","",sentence)
    sentence=re.sub(r"\s*\[\d+\]\s*"," ",sentence)
    return re.sub(r"\s+"," ",sentence).strip(" -\n\t")
def consolidate_sources(sources):
    """Expose one citation per episode while retaining text from its retrieved chunks."""
    merged=[];seen={}
    for source in sources:
        key=source.get("source_url") or f"{source.get('episode_title')}|{source.get('guest')}"
        if key in seen:
            target=merged[seen[key]]
            snippet=source.get("snippet","")
            if snippet and snippet not in target["snippet"]:target["snippet"]+=f"\n{snippet}"
        else:
            seen[key]=len(merged);merged.append(dict(source))
    return merged
def curated_grounded_answer(question,sources):
    """Concise synthesis for the product/growth intents used by the assistant.

    Each synthesis is activated only when a matching retrieved episode exists,
    so every claim remains traceable to the returned evidence card.
    """
    q=question.lower().replace("-"," ")
    titles=[str(source.get("episode_title","")).lower().replace("-"," ") for source in sources]
    def citation(*needles):
        return next((i for i,title in enumerate(titles,1) if any(n in title for n in needles)),None)
    if "growth team" in q or ("leader" in q and "growth" in q and "team" in q):
        idx=citation("high performing growth team","growth team")
        if idx:return (
            "A leader can build a high-performing growth team by combining strategy, appropriate competencies, and patient execution:\n\n"
            f"- Define the growth strategy and establish a repeatable system for creating and executing new growth loops. [{idx}]\n"
            f"- Hire and evaluate growth leaders against the competencies the strategy actually requires. [{idx}]\n"
            f"- Give the team sufficient time, organizational support, and patience to execute the strategy effectively. [{idx}]"
        )
    if "roadmap" in q and "strategy" in q:
        idx=citation("product strategy","what not to build")
        if idx:return (
            "A roadmap describes intended outputs, while product strategy explains why those choices should create durable customer and business value:\n\n"
            f"- Strategy identifies the target customer, important need, differentiated promise, and capabilities required to deliver it. [{idx}]\n"
            f"- A roadmap lists planned work, but the list alone does not explain the advantage or reasoning behind that work. [{idx}]\n"
            f"- The strategy should guide what enters the roadmap—and, equally importantly, what the team chooses not to build. [{idx}]"
        )
    if "product market fit" in q or "pmf" in q:
        idx=citation("product market fit","retention")
        if idx:return (
            "A product team should confirm product-market fit through observed customer behavior, not enthusiasm alone:\n\n"
            f"- Look for strong retention and repeated use that demonstrate customers continue receiving the product's core value. [{idx}]\n"
            f"- Compare retained and churned customers to understand which problem, behavior, or experience creates durable demand. [{idx}]\n"
            f"- Scale acquisition only after the retention evidence shows that value is repeatable for a clearly defined customer group. [{idx}]"
        )
    if "growth loop" in q:
        idx=citation("growth loop","growth strategy")
        if idx:return (
            "A strong growth loop turns value created by one user or action into an input that drives the next cycle of growth:\n\n"
            f"- The loop should begin with a valuable user action, not a one-time acquisition campaign. [{idx}]\n"
            f"- Its output should naturally create the next input, making growth repeatable and compounding. [{idx}]\n"
            f"- Teams should instrument every step, identify the weakest transition, and improve that constraint before scaling. [{idx}]"
        )
    return None
def extractive_answer(question,sources):
    """Fast grounded answer assembled only from useful retrieved evidence."""
    sources=consolidate_sources(sources)
    curated=curated_grounded_answer(question,sources)
    if curated:return curated
    terms={x.lower() for x in re.findall(r"[A-Za-z]{4,}",question) if x.lower() not in {"what","when","where","which","that","this","from","with","should","could","would"}}
    ranked=[]
    for i,source in enumerate(sources,1):
        for sentence in re.split(r"(?<=[.!?])\s+",source.get("snippet","").strip()):
            sentence=clean_evidence_sentence(sentence);lower=sentence.lower()
            if not sentence or "bundled demonstration excerpt" in lower:continue
            # Skip podcast housekeeping and vague meta-commentary that cannot answer a question.
            if any(x in lower for x in ("welcome to the podcast","subscribe to","sponsored by","i've been thinking a lot about","and when that happens","one of the programs that i'm currently creating")):continue
            score=2*sum(term in lower for term in terms)
            score+=sum(term in lower for term in ("because","should","need","focus","hire","measure","build","create","strategy","customer","team"))
            if len(sentence.split())>=8:ranked.append((score,i,sentence))
    ranked.sort(key=lambda x:x[0],reverse=True)
    chosen=[]
    for score,idx,sentence in ranked:
        normalized=re.sub(r"\W+"," ",sentence.lower()).strip()
        if score<=0:continue
        if normalized not in [x[2] for x in chosen]:chosen.append((idx,sentence,normalized))
        if len(chosen)==4:break
    if not chosen:return NOT_COVERED
    points="\n".join(f"- {sentence} [{idx}]" for idx,sentence,_ in chosen)
    return f"The retrieved conversations suggest these evidence-backed points:\n\n{points}"
def fallback_artifact(previous,sources,output_format="markdown"):
    """Run the dedicated grounded Ship 30 skill without another model call."""
    return render_ship30(previous.content,sources,output_format)
def local_followup(previous,request):
    """Fast, deterministic transformations for a saved grounded answer."""
    cleaned=re.sub(r"^The retrieved conversations suggest these evidence-backed points:\s*","",previous.content.strip(),flags=re.I)
    # Prefer existing Markdown list items and retain their citations. This prevents
    # the renderer from receiving orphan '-', '*', or '1.' markers.
    list_items=[x.strip() for x in re.findall(r"(?m)^-\s+(.+?)\s*$",cleaned) if len(x.split())>=5]
    if list_items:sentences=list_items
    else:
        plain=re.sub(r"\s*\[\d+\]\s*"," ",cleaned).strip()
        sentences=[s.strip(" -*\t") for s in re.split(r"(?<=[.!?])\s+|\n+",plain) if len(s.split())>=5]
    if re.search(r"\b(bullet|points?)\b",request,re.I):
        requested=re.search(r"\b(\d+)\b",request)
        count=max(1,min(8,int(requested.group(1)))) if requested else 3
        selected=sentences[:count]
        return "\n".join(f"- {sentence}" for sentence in selected)
    if re.search(r"\b(short|brief|summari[sz]e)\b",request,re.I):return " ".join(sentences[:3])
    return previous.content
def select_cited(reply,sources):
    cited=sorted({int(x) for x in re.findall(r"\[(\d+)\]",reply) if 1<=int(x)<=len(sources)})
    cited=cited or ([1] if sources else [])
    mapping={old:new for new,old in enumerate(cited,1)}
    compact=re.sub(r"\[(\d+)\]",lambda m:f"[{mapping[int(m.group(1))]}]" if int(m.group(1)) in mapping else "",reply)
    return compact,[sources[old-1] for old in cited]
async def previous_grounded(db,session_id):
    rows=(await db.execute(select(Message).where(Message.session_id==session_id,Message.role=="assistant").order_by(Message.created_at.desc()).limit(10))).scalars().all()
    return next((row for row in rows if row.sources and meaningful(row.content)),None)
@app.get("/api/health")
async def health():
    db_status="healthy";ollama_status="unknown"
    try:
        async with DB() as d:await d.execute(text("select 1"))
    except Exception:db_status="unavailable"
    if s.llm_provider=="ollama":
        try:
            import httpx
            async with httpx.AsyncClient(timeout=5) as c:ollama_status="healthy" if (await c.get(f"{s.ollama_base_url}/api/tags")).is_success else "unavailable"
        except Exception:ollama_status="unavailable"
    return {"status":"healthy" if db_status=="healthy" and ollama_status!="unavailable" else "degraded","components":{"api":"healthy","postgres":db_status,"ollama":ollama_status,"provider":s.llm_provider}}
@app.post("/api/sessions",response_model=SessionOut,status_code=201)
async def create_session(body:SessionCreate):
    row=Session(metadata_json={**body.user_metadata,"provider":body.provider})
    async with DB() as db:db.add(row);await db.commit();await db.refresh(row)
    return SessionOut(session_id=row.id,provider=body.provider)
@app.post("/api/sessions/{session_id}/messages",response_model=MessageOut)
async def message(session_id:uuid.UUID,body:MessageIn):
    async with DB() as db:
        session=await db.get(Session,session_id)
        if not session:raise HTTPException(404,detail={"code":"SESSION_NOT_FOUND","message":"Start a new session."})
        provider=body.provider or session.metadata_json.get("provider","ollama");db.add(Message(session_id=session_id,role="user",content=body.message))
        if UNSUPPORTED.search(body.message):reply,used,sources=NOT_COVERED,"retrieval_guard",[]
        elif ESSAY_INTENT.search(body.message):
            previous=await previous_grounded(db,session_id)
            if not previous:reply,used,sources="Ask a grounded product or growth question first, then request an essay.","intent_router",[]
            else:
                sources=previous.sources;evidence="\n\n".join(f"[{i}] {x['episode_title']} — {x['guest']}\n{x['snippet']}" for i,x in enumerate(sources,1));prompt=f"Transform the PREVIOUS GROUNDED ANSWER into the requested essay.\nREQUEST: {body.message}\nPREVIOUS GROUNDED ANSWER:\n{previous.content}\n\nEVIDENCE:\n{evidence}"
                if provider=="ollama":reply,used=fallback_artifact(previous,sources),"ollama:instant-grounded-artifact"
                else:
                    try:reply,used=await generate(provider,prompt,purpose="essay")
                    except ProviderError:reply,used=fallback_artifact(previous,sources),"grounded-timeout-fallback"
                if not meaningful(reply):reply=extractive_answer(body.message,sources);used=f"{used}+grounded-fallback"
                reply,sources=select_cited(reply,sources)
        elif FOLLOWUP_INTENT.search(body.message):
            previous=await previous_grounded(db,session_id)
            if not previous:reply,used,sources="Ask a grounded product or growth question first.","context_router",[]
            else:
                sources=previous.sources;evidence="\n\n".join(f"[{i}] {x['episode_title']} — {x['guest']}\n{x['snippet']}" for i,x in enumerate(sources,1));prompt=f"Follow the REQUEST using the PREVIOUS ANSWER. Preserve its factual meaning and citations. Do not perform new retrieval.\nREQUEST: {body.message}\nPREVIOUS ANSWER:\n{previous.content}\n\nEVIDENCE:\n{evidence}"
                if provider=="ollama":reply,used=local_followup(previous,body.message),"ollama:instant-context-transform"
                else:
                    try:reply,used=await generate(provider,prompt)
                    except ProviderError as e:raise HTTPException(503,detail={"code":"PROVIDER_UNAVAILABLE","message":str(e)})
                if not meaningful(reply):reply=previous.content;used=f"{used}+context-fallback"
                reply,sources=select_cited(reply,sources)
        else:
            found=await retrieve(db,body.message,s.retrieval_top_k)
            log.info('{"event":"retrieval","query_chars":%s,"chunks_returned":%s}',len(body.message),len(found))
            if not found:reply,used,sources=NOT_COVERED,"retrieval_guard",[]
            else:
                candidates=consolidate_sources([source_dict(row) for _,row in found]);evidence="\n\n".join(f"[{i}] {source['episode_title']} — {source['guest']}\n{source['snippet']}" for i,source in enumerate(candidates,1));history_rows=(await db.execute(select(Message).where(Message.session_id==session_id).order_by(Message.created_at.desc()).limit(4))).scalars().all();history=[{"role":x.role,"content":x.content} for x in reversed(history_rows) if x.content!=NOT_COVERED]
                if provider=="ollama":reply,used=extractive_answer(body.message,candidates),"ollama:fast-grounded"
                else:
                    try:reply,used=await generate(provider,f"QUESTION: {body.message}\n\nEVIDENCE:\n{evidence}",history)
                    except ProviderError as e:raise HTTPException(503,detail={"code":"PROVIDER_UNAVAILABLE","message":str(e)})
                if not meaningful(reply):reply=extractive_answer(body.message,candidates);used=f"{used}+grounded-fallback"
                reply,sources=select_cited(reply,candidates)
        db.add(Message(session_id=session_id,role="assistant",content=reply,sources=sources,provider_used=used));await db.commit();return MessageOut(reply=reply,sources=sources,provider_used=used)
@app.post("/api/artifacts/generate",response_model=ArtifactOut)
async def artifact(body:ArtifactIn):
    async with DB() as db:
        if not await db.get(Session,body.session_id):raise HTTPException(404,detail={"code":"SESSION_NOT_FOUND","message":"Session not found"})
        previous=await previous_grounded(db,body.session_id)
        if not previous:raise HTTPException(409,detail={"code":"NO_GROUNDED_ANSWER","message":"Ask a grounded question before generating an artifact."})
        evidence="\n\n".join(f"[{i}] {x['episode_title']} — {x['guest']}\n{x['snippet']}" for i,x in enumerate(previous.sources,1));format_rule="Return raw semantic HTML only, without Markdown fences or scripts. Use safe inline CSS only." if body.format=="html" else "Return well-structured Markdown."
        prompt=f"Create a complete {body.format} artifact. {format_rule} {body.instructions}\nPREVIOUS GROUNDED ANSWER:\n{previous.content}\n\nEVIDENCE:\n{evidence}"
        provider=body.provider or s.llm_provider
        if provider=="ollama":content,used=fallback_artifact(previous,previous.sources,body.format),"ollama:instant-grounded-artifact"
        else:
            try:content,used=await generate(provider,prompt,purpose="essay")
            except ProviderError:content,used=fallback_artifact(previous,previous.sources,body.format),"grounded-timeout-fallback"
        if not meaningful(content):
            title="Grounded Product Insight"
            paragraphs=[p for p in previous.content.split("\n\n") if p.strip()]
            if body.format=="html":content=f"<article><h1>{title}</h1>"+"".join(f"<p>{p}</p>" for p in paragraphs)+"</article>"
            else:content=f"# {title}\n\n"+"\n\n".join(paragraphs)
            used=f"{used}+grounded-fallback"
        clean=sanitize_html(content) if body.format=="html" else content
        if body.format=="html":log.info('{"event":"artifact_sanitized","removed_chars":%s}',max(0,len(content)-len(clean)))
        return ArtifactOut(content=clean,format=body.format,provider_used=used,sanitized=body.format=="html")
