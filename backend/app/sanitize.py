import bleach
from bleach.css_sanitizer import CSSSanitizer
ALLOWED_TAGS={"html","head","body","main","section","article","header","footer","h1","h2","h3","h4","p","a","strong","em","ul","ol","li","blockquote","code","pre","table","thead","tbody","tr","th","td","div","span","hr","br"}
ALLOWED_ATTRS={"a":["href","title","target","rel"],"* [unused]":[]}
def sanitize_html(value:str)->str:
    css=CSSSanitizer(allowed_css_properties=["background","background-color","border","border-color","border-radius","color","display","font-family","font-size","font-style","font-weight","gap","line-height","margin","margin-bottom","margin-left","margin-right","margin-top","max-width","padding","padding-bottom","padding-left","padding-right","padding-top","text-align","text-decoration","width"])
    return bleach.clean(value,tags=ALLOWED_TAGS,attributes={"a":["href","title","target","rel","style","class"],"*":["style","class"]},protocols={"http","https","mailto"},strip=True,strip_comments=True,css_sanitizer=css)
