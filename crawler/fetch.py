import asyncio, re
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
import httpx
from selectolax.parser import HTMLParser

HELP_PAT = re.compile(r"(help|docs?|support|faq|guide|manual|справк|помощ|документац)", re.I)
MAX_PAGES = 40

async def crawl(start_url: str, max_pages: int = MAX_PAGES):
    base = urlparse(start_url)
    async with httpx.AsyncClient(
        follow_redirects=True, timeout=15.0,
        headers={"User-Agent": "SiteGuideBot/1.0 (diploma project)"}
    ) as client:
        # robots.txt — уважаем правила
        rp = RobotFileParser()
        try:
            r = await client.get(f"{base.scheme}://{base.netloc}/robots.txt")
            rp.parse(r.text.splitlines())
        except Exception:
            rp = None

        queue, seen, pages = [start_url], {start_url}, []
        while queue and len(pages) < max_pages:
            url = queue.pop(0)
            if rp and not rp.can_fetch("*", url):
                continue
            try:
                r = await client.get(url)
                if "text/html" not in r.headers.get("content-type", ""):
                    continue
            except Exception:
                continue
            pages.append({"url": url, "html": r.text})

            # собираем внутренние ссылки, справку — в начало очереди
            tree = HTMLParser(r.text)
            links = []
            for a in tree.css("a[href]"):
                u = urljoin(url, a.attributes.get("href", ""))
                pu = urlparse(u)
                if pu.netloc == base.netloc and u not in seen:
                    links.append(u.split("#")[0])
            for u in links:
                if u not in seen and len(seen) < max_pages * 5:
                    seen.add(u)
                    if HELP_PAT.search(u):
                        queue.insert(0, u)   # приоритет справке
                    else:
                        queue.append(u)
            await asyncio.sleep(0.3)  # вежливость к серверу
    return pages
