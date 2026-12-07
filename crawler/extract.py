import trafilatura
from selectolax.parser import HTMLParser

def extract_page(html: str) -> dict:
    text = trafilatura.extract(html, include_comments=False,
                               include_tables=True) or ""
    tree = HTMLParser(html)
    title = tree.css_first("title")
    headings = [h.text(strip=True) for h in tree.css("h1,h2,h3") if h.text(strip=True)]
    return {
        "title": title.text(strip=True) if title else "",
        "headings": headings[:30],
        "text": text.strip()[:20000],  # ограничение на страницу
    }
