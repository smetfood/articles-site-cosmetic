#!/usr/bin/env python3
"""Envoie un article et ses photos sur WordPress, en brouillon uniquement.

Usage : python3 scripts/brouillon.py articles/<slug> <dossier des photos>

L'authentification est ajoutée par l'environnement : aucun secret ici.
Les identifiants WordPress sont gardés dans article.json, donc une relance
met à jour le même brouillon. Un article déjà publié n'est jamais modifié.
"""
import json
import pathlib
import sys
import urllib.request

API = "https://cosmetic.cosmetfood.net/wp-json/wp/v2"


def call(method, path, data=None, headers=None):
    if isinstance(data, dict):
        data = json.dumps(data).encode()
        headers = {"Content-Type": "application/json"}
    req = urllib.request.Request(
        API + path, data=data, method=method,
        headers={"User-Agent": "articles-site/1.0", **(headers or {})})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def main(folder, photos):
    folder, photos = pathlib.Path(folder), pathlib.Path(photos)
    meta_file = folder / "article.json"
    meta = json.loads(meta_file.read_text())
    html = (folder / "article.html").read_text()

    def save():
        meta_file.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")

    if meta.get("id"):
        status = call("GET", f"/posts/{meta['id']}?context=edit")["status"]
        if status != "draft":
            sys.exit(f"Article {meta['id']} au statut « {status} » : rien n'est modifié.")

    for photo in meta["photos"]:
        if not photo.get("id"):
            media = call("POST", "/media", (photos / photo["fichier"]).read_bytes(), {
                "Content-Type": "image/jpeg",
                "Content-Disposition": f'attachment; filename="{photo["fichier"]}"'})
            photo["id"], photo["url"] = media["id"], media["source_url"]
            save()
            call("POST", f"/media/{media['id']}", {"alt_text": photo["alt"], "title": photo["alt"]})
        html = html.replace("{{url:%s}}" % photo["fichier"], photo["url"])
        html = html.replace("{{id:%s}}" % photo["fichier"], str(photo["id"]))
    if "{{" in html:
        sys.exit("Une photo citée dans article.html manque dans article.json.")

    fields = {
        "status": "draft", "title": meta["titre"], "slug": folder.name,
        "excerpt": meta["extrait"], "content": html,
        "categories": [meta["categorie"]]}
    if meta["photos"]:
        fields["featured_media"] = meta["photos"][0]["id"]
    post = call("POST", f"/posts/{meta['id']}" if meta.get("id") else "/posts", fields)
    meta["id"] = post["id"]
    save()
    print(post["id"], post["status"], post["link"])


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
