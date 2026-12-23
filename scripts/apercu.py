#!/usr/bin/env python3
"""Aperçu d'un brouillon : son contenu placé dans la mise en page réelle du site.

Usage : python3 scripts/apercu.py articles/<slug> "22 décembre 2026" sortie.html
Ouvrir ensuite sortie.html dans un navigateur et en faire une capture.
"""
import json
import pathlib
import re
import sys
import urllib.request

SITE = "https://cosmetic.cosmetfood.net"
MODELE = SITE + "/huile-argan-origine-usages-cosmetique/"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "articles-site/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode()


folder, date, out = sys.argv[1:]
meta = json.loads((pathlib.Path(folder) / "article.json").read_text())
post = json.loads(get(f"{SITE}/wp-json/wp/v2/posts/{meta['id']}?context=edit"))
page = re.sub(r"<script\b.*?</script>", "", get(MODELE), flags=re.S)
page = page.replace("<head>", f'<head><base href="{SITE}/"><style>[id*=cmplz],'
                    "[class*=cmplz-cookiebanner]{display:none!important}</style>", 1)
page = re.sub(r"(<h1[^>]*wp-block-post-title[^>]*>).*?</h1>",
              lambda m: m[1] + post["title"]["rendered"] + "</h1>", page, count=1, flags=re.S)
page = re.sub(r"\d{1,2} décembre 2026", date, page)
start = page.index(">", page.index('class="entry-content')) + 1
end = page.index("</p>", page.index("via Wikimedia Commons", start)) + 4
page = page[:start] + post["content"]["rendered"] + page[end:]


def featured(m):
    tag = re.sub(r' (srcset|sizes)="[^"]*"', "", m[0])
    return re.sub(r'src="[^"]*"', f'src="{meta["photos"][0]["url"]}"', tag, count=1)


page = re.sub(r"<img[^>]*wp-post-image[^>]*>", featured if meta["photos"] else "", page, count=1)
pathlib.Path(out).write_text(page.replace('loading="lazy"', ""))
