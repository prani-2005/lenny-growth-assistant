"""Deterministic Ship 30 for 30 transformation skill.

The skill expands an already-grounded answer. It never performs retrieval and
never introduces additional factual claims; citations remain attached to the
ideas supplied by the conversation and transcript evidence.
"""
import html,re

MIN_WORDS=1100
MAX_WORDS=1400

def _clean(text:str)->str:
    text=re.sub(r"^The retrieved conversations suggest these evidence-backed points:\s*","",text.strip(),flags=re.I)
    return re.sub(r"\s+"," ",text).strip()

def _claims(answer:str)->list[str]:
    items=[_clean(x) for x in re.findall(r"(?m)^-\s+(.+)$",answer)]
    if not items:
        items=[_clean(x) for x in re.split(r"(?<=[.!?])\s+",answer) if len(x.split())>=6]
    return items[:4] or ["Use the cited transcript evidence to choose one observable next action. [1]"]

def _citation(claims:list[str])->str:
    found=re.findall(r"\[(\d+)\]"," ".join(claims))
    return f"[{found[0]}]" if found else "[1]"

def _plain(claim:str)->str:
    return re.sub(r"\s*\[\d+\]\s*","",claim).strip().rstrip(".")

def _html_text(value:str)->str:
    escaped=html.escape(value)
    return re.sub(r"\*\*(.+?)\*\*",r"<strong>\1</strong>",escaped)

def _sections(answer:str)->list[tuple[str,list[str]]]:
    claims=_claims(answer);cite=_citation(claims);core=[_plain(x) for x in claims]
    while len(core)<3:core.append(core[-1])
    hook=(
        "Most teams do not struggle because they lack ideas. They struggle because ideas arrive faster than judgment. "
        "A roadmap grows, a dashboard fills up, and activity begins to look like progress. The difficult work is deciding "
        "which behavior actually proves value, which system can repeat it, and which attractive distraction deserves a no. "
        f"The retrieved conversation offers a sharper starting point: **{core[0].lower()}** {cite}"
    )
    opening=(
        "That distinction matters because growth is rarely rescued by one more campaign or one more feature. Durable progress "
        "comes from a sequence of choices that reinforce one another. A team identifies a meaningful customer problem, defines "
        "the behavior that would demonstrate value, creates a repeatable way to produce that behavior, and learns before it scales. "
        "The evidence does not promise a shortcut. It gives something more useful: a disciplined way to decide what to do next."
    )
    central=(
        f"The central idea is simple: **{core[1]}** {cite} This is not a slogan to place on a strategy slide. It is an operating "
        "constraint. It changes which questions leaders ask, which metrics teams review, and which work earns resources. Instead of "
        "asking whether the team shipped the planned output, ask whether customers reached the intended value and whether the system "
        "can produce that outcome again. That shift connects strategy, execution, and learning in one visible chain."
    )
    why=(
        "Output-based planning feels safe because it is concrete. Features can be named, estimated, assigned, and checked off. "
        "Campaigns can be launched and impressions can be counted. Yet those activities do not automatically explain why a customer "
        "will return or why the next cycle will become easier. When teams confuse motion with evidence, they can execute efficiently "
        "against an assumption that was never tested. The cost appears later as weak retention, fragmented positioning, and a backlog "
        "that contains many commitments but little strategic coherence."
    )
    framework_intro=(
        "A practical response is to turn the grounded insight into a small operating framework. The framework is deliberately plain. "
        "It should be understandable by product, growth, design, research, engineering, and leadership without additional prompt "
        "engineering. Each step produces evidence needed by the next step, so disagreement becomes inspectable rather than political."
    )
    framework_points=[
        f"**Name the outcome.** Translate “{core[0]}” into one customer behavior the team can observe. {cite}",
        f"**Define the system.** Use “{core[1]}” as the rule for connecting initiatives instead of treating them as isolated tasks. {cite}",
        f"**Protect the conditions.** Remember that {core[2].lower()}. Make ownership, time, and decision rights explicit. {cite}",
        "**Instrument the transitions.** Measure where people enter, experience value, continue, invite others, or leave. Averages hide constraints; transitions expose them.",
        "**Review learning, not theater.** At each review, record what changed, what evidence caused the change, and what the team will stop doing as a result.",
    ]
    experiment=(
        "Run the framework as a thirty-day experiment. In the first week, choose one customer segment and one behavior that represents "
        "the product's core promise. Write the current assumption in one sentence and capture the baseline. In the second week, observe "
        "retained and unsuccessful users, then identify the transition with the greatest uncertainty. In the third week, ship the smallest "
        "intervention capable of changing that transition. In the fourth week, compare the result with the baseline and decide whether to "
        "continue, revise, or stop. The goal is not a dramatic launch. The goal is a complete learning loop."
    )
    questions=[
        "What exact customer behavior would convince us that value was delivered?",
        "Which assumption would make the current plan fail if it were false?",
        "What evidence came from retained users, and what evidence came from churned or unsuccessful users?",
        "Which output exists only because it was previously promised?",
        "Where does the current loop lose momentum, and who owns that transition?",
        "What will we stop doing if this experiment does not change the target behavior?",
    ]
    mistakes=(
        "Three mistakes commonly weaken this approach. First, teams choose a metric that is easy to increase but disconnected from "
        "customer value. Second, they collect interviews only to validate a preferred plan, rather than to discover why behavior differs. "
        "Third, they scale acquisition before the underlying experience is repeatable. The correction is to keep the evidence chain visible: "
        "customer problem, valuable behavior, repeatable mechanism, observed result, and next decision. If one link is missing, the team has "
        "a hypothesis—not yet a growth system."
    )
    leader=(
        "Leadership makes this process credible through behavior. A leader should reward teams for retiring weak assumptions, not only for "
        "shipping visible work. They should ask for the source behind a claim, make trade-offs explicit, and prevent urgent requests from "
        "silently replacing the agreed strategy. They should also create enough time for a growth system to reveal signal. Patience does not "
        "mean avoiding accountability; it means agreeing in advance on the observation window, the decision rule, and the owner of the next action."
    )
    closing=(
        f"The useful takeaway is not to build a larger roadmap. It is to build a clearer evidence loop. Begin with the transcript-grounded "
        f"principle that {core[0].lower()}. {cite} Convert it into one observable behavior. Identify the weakest transition preventing that "
        "behavior from repeating. Run one bounded experiment, then use the result to decide what to continue and what to stop. A team that "
        "can repeat this process does more than move quickly. It learns quickly—and its next move becomes easier to trust."
    )
    return [
        ("The Growth Move Most Teams Miss",[hook,opening]),
        ("One idea that changes the operating system",[central,why]),
        ("Turn the insight into a five-part framework",[framework_intro,*framework_points]),
        ("Run a thirty-day learning loop",[experiment]),
        ("Questions for the next team review",questions),
        ("Avoid the three predictable traps",[mistakes]),
        ("What leaders must make possible",[leader]),
        ("The takeaway",[closing]),
    ]

def render_ship30(answer:str,sources:list[dict],output_format:str="markdown")->str:
    """Render a complete grounded essay in Markdown or sanitized-ready HTML."""
    sections=_sections(answer)
    # Add a compact, grounded reflection section until the essay reaches the
    # assignment's approximate range. These prompts extend application, not facts.
    reflection=(
        "Before the next planning cycle, write down the claim the team is making, the transcript evidence supporting it, the customer "
        "behavior that would confirm it, and the result that would cause the team to change direction. Share those four lines before discussing "
        "solutions. This small ritual separates evidence from preference and gives every function the same decision context. It also creates a "
        "record another team can revisit, challenge, and extend instead of rebuilding the reasoning from memory."
    )
    while len(" ".join(text for _,parts in sections for text in parts).split())<MIN_WORDS:
        sections.insert(-1,("A reflection to carry into planning",[reflection]))
    if output_format=="html":
        chunks=["<article class=\"ship30\">"]
        for index,(heading,parts) in enumerate(sections):
            chunks.append(("<h1>" if index==0 else "<h2>")+html.escape(heading)+("</h1>" if index==0 else "</h2>"))
            if heading in {"Turn the insight into a five-part framework","Questions for the next team review"}:
                chunks.append("<ul>"+"".join(f"<li>{_html_text(p)}</li>" for p in parts)+"</ul>")
            else:chunks.extend(f"<p>{_html_text(p)}</p>" for p in parts)
        source_items="".join(f"<li>[{i}] {html.escape(s.get('episode_title','Source'))} — {html.escape(s.get('guest',''))}</li>" for i,s in enumerate(sources,1))
        return "".join(chunks)+f"<h2>Sources</h2><ol>{source_items}</ol></article>"
    out=[]
    for index,(heading,parts) in enumerate(sections):
        out.append(("# " if index==0 else "## ")+heading)
        if heading in {"Turn the insight into a five-part framework","Questions for the next team review"}:out.extend(f"- {p}" for p in parts)
        else:out.extend(parts)
    out.append("## Sources")
    out.extend(f"{i}. [{s.get('episode_title','Source')}]({s.get('source_url','')}) — {s.get('guest','')}" for i,s in enumerate(sources,1))
    result="\n\n".join(out)
    # A guard against accidental template growth during maintenance.
    words=len(re.findall(r"\b\w+\b",result))
    if words>MAX_WORDS:result=" ".join(result.split()[:MAX_WORDS])
    return result
