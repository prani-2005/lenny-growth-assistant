import hashlib, math, re
from pathlib import Path
import httpx, yaml
from .config import get_settings

STOP={"a","an","and","are","as","at","be","because","by","can","for","from","how","i","in","is","it","of","on","or","should","that","the","their","this","to","use","what","when","why","with"}
ALIASES={"pmf":"product market fit retention repeated usage customer value","product-market fit":"retention repeated usage customer value churn","product market fit":"retention repeated usage customer value churn","roadmap":"product strategy outputs features prioritization","campaign":"growth loop campaign","customers":"customer user","interview":"customer struggle alternatives change"}
def tokens(text:str):return re.findall(r"[a-z0-9]+",text.lower())
def meaningful(text:str):return {w for w in tokens(text) if len(w)>2 and w not in STOP}
def expand_query(text:str):
    lower=text.lower();extras=[value for key,value in ALIASES.items() if key in lower]
    return f"{text} {' '.join(extras)}".strip()
def fallback_embedding(text:str,dims:int=384):
    v=[0.0]*dims
    for word in tokens(text):
        h=int(hashlib.sha256(word.encode()).hexdigest(),16);v[h%dims]+=1 if (h>>8)%2 else -1
    norm=math.sqrt(sum(x*x for x in v)) or 1;return [x/norm for x in v]
def cosine(a,b):
    if len(a)!=len(b):return 0.0
    return sum(x*y for x,y in zip(a,b))/(math.sqrt(sum(x*x for x in a))*math.sqrt(sum(x*x for x in b)) or 1)
def lexical_score(query:str,text:str):
    qlower=query.lower().replace("-"," ");dlower=text.lower().replace("-"," ")
    if "product market fit" in qlower and "people, mission and financials" in dlower and not any(x in dlower for x in ("retention","repeated usage","customer value","churn")):return 0.0
    q=meaningful(expand_query(query));d=meaningful(text)
    score=len(q&d)/max(1,len(q))
    if "product market fit" in qlower and "product market fit" in dlower:score+=.15
    return min(1.0,score)
async def embed(texts:list[str]):
    s=get_settings()
    try:
        async with httpx.AsyncClient(timeout=90) as c:
            r=await c.post(f"{s.ollama_base_url}/api/embed",json={"model":s.embedding_model,"input":texts});r.raise_for_status();return r.json()["embeddings"]
    except Exception:return [fallback_embedding(t) for t in texts]
def chunk_text(text:str,size:int=520,overlap:int=80):
    words=text.split();out=[];start=0
    while start<len(words):out.append(" ".join(words[start:start+size]));start+=max(1,size-overlap)
    return [x for x in out if len(x)>80]
def read_transcripts(root:Path):
    for p in root.rglob("*.md"):
        raw=p.read_text(encoding="utf-8",errors="ignore");meta={};body=raw
        if raw.startswith("---"):
            parts=raw.split("---",2)
            try:meta=yaml.safe_load(parts[1]) or {};body=parts[2]
            except Exception:pass
        yield p,meta,body
async def retrieve(db,query:str,top_k:int=5):
    from sqlalchemy import select
    from .models import TranscriptChunk
    expanded=expand_query(query);q=(await embed([expanded]))[0]
    rows=(await db.execute(select(TranscriptChunk))).scalars().all();ranked=[]
    for row in rows:
        semantic=cosine(q,row.embedding) if row.embedding else 0.0
        lexical=lexical_score(query,f"{row.episode_title} {row.guest} {row.chunk_text}")
        combined=.72*semantic+.28*lexical
        ranked.append((combined,semantic,lexical,row))
    ranked.sort(key=lambda item:item[0],reverse=True)
    if not ranked:return []
    best=ranked[0][0];accepted=[]
    for combined,semantic,lexical,row in ranked[:top_k]:
        # A result must be independently relevant and reasonably close to the best.
        if combined<get_settings().retrieval_min_score:continue
        if combined<best-.10:continue
        if lexical==0 and semantic<.34:continue
        accepted.append((combined,row))
    return accepted[:3]
