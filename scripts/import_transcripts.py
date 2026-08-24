"""Import authorized Lenny transcript Markdown files into the local data folder."""
import argparse,shutil
from pathlib import Path
import yaml

TOPICS={
    "product-market-fit":("product-market fit","retention","churn","repeat usage"),
    "growth":("growth loop","growth strategy","acquisition","activation"),
    "strategy":("product strategy","roadmap","prioritization","what not to build"),
    "research":("customer research","customer interview","user research","customer discovery"),
    "leadership":("leadership","high-performing team","management","hiring"),
    "experimentation":("experiment","hypothesis","a/b test","metrics"),
    "positioning":("positioning","differentiation","category","market"),
    "product-development":("product development","product management","product team","product-led"),
}
PREFERRED_TITLES={
    "product-market-fit":("product-market fit","product market fit"),
    "growth":("growth loops","growth strategy"),
    "strategy":("product strategy","what not to build"),
    "research":("customer research","customer interview"),
    "leadership":("high-performing growth team","growth team"),
    "experimentation":("experimentation","a/b testing"),
    "positioning":("positioning","category creation"),
    "product-development":("product development","product management"),
}

def metadata(path:Path):
    raw=path.read_text(encoding="utf-8",errors="ignore")
    if not raw.startswith("---"):return {}
    try:return yaml.safe_load(raw.split("---",2)[1]) or {}
    except Exception:return {}
def main():
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("--limit",type=int,default=20);p.add_argument("--destination",type=Path,default=Path("data/transcripts"));p.add_argument("--replace",action="store_true",help="Replace the evaluator transcript set");args=p.parse_args()
    candidates=[];selected=[]
    for path in args.source.rglob("transcript.md"):
        meta=metadata(path)
        if not (meta.get("title") and meta.get("guest") and (meta.get("youtube_url") or meta.get("episode_url"))):continue
        raw=path.read_text(encoding="utf-8",errors="ignore").lower();candidates.append((path,meta,raw))
    used=set()
    for topic,keywords in TOPICS.items():
        preferred=PREFERRED_TITLES[topic]
        def score(item):
            title=str(item[1].get("title","")).lower()
            # Episode-title matches dominate incidental mentions in transcript text.
            title_score=sum(100 for phrase in preferred if phrase in title)
            topic_title_score=sum(25 for phrase in keywords if phrase in title)
            body_score=min(20,sum(item[2].count(word) for word in keywords))
            return title_score+topic_title_score+body_score
        ranked=sorted(candidates,key=score,reverse=True)
        match=next((item for item in ranked if item[0] not in used and score(item)>0),None)
        if match:selected.append((match[0],match[1]));used.add(match[0])
        if len(selected)>=args.limit:break
    for path,meta,_ in candidates:
        if len(selected)>=args.limit:break
        if path not in used:selected.append((path,meta));used.add(path)
    if not selected:raise SystemExit("No valid transcript.md files with title, guest, and URL metadata were found.")
    if args.replace and args.destination.exists():shutil.rmtree(args.destination)
    args.destination.mkdir(parents=True,exist_ok=True)
    for source,meta in selected:
        slug=source.parent.name;target=args.destination/slug;target.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target/"transcript.md")
    print(f"Imported {len(selected)} transcripts. Rebuild the transcript index before testing.")
if __name__=="__main__":main()
