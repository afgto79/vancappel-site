#!/usr/bin/env python3
"""Assemble le site publié par GitHub Pages à partir du dépôt public et du dépôt privé.

Usage : python3 assemble.py <dépôt public> <dépôt privé> <dossier de sortie>

- Copie le dépôt public (sans .git, .github).
- Ajoute les pages en réserve du dépôt privé (dossier pages/).
- Lit status.json du dépôt privé : chaque chemin de "withdrawn", et chaque page en réserve absente
  de "reserve_online", est remplacé, à la même adresse, par une page d'attente dans sa langue.
- Retire des autres pages : liens hreflang vers une page en retrait, éléments data-gate
  pointant vers une page en retrait ; retire ces adresses de sitemap.xml et llms.txt.
- Pages en retrait (dont toute page en réserve absente de reserve_online) : page d'attente en noindex,
  hors sitemap.xml et llms.txt, y compris après la levée du noindex du site (15/12/2026).
- Tant que l'accueil est en noindex, force aussi noindex sur les pages en réserve mises en ligne.
- Mentions légales, éditeur : si status.json porte "editor": "architecte", les pages du dossier editeur/ du
  dépôt privé (mentions légales FR/EN/IT/AR au nom de l'architecte) remplacent les pages publiques de même
  chemin ; sinon elles ne sont pas utilisées. Réglé depuis l'onglet Mentions légales de /gestion/.
- Mentions légales : l'emplacement <p data-rcpro hidden></p> émis par le build est rempli avec l'assurance
  RC pro saisie dans l'espace de gestion (legal.json du dépôt privé), dans la langue de la page ; il est
  supprimé tant que l'assureur, le n° de contrat ou la couverture manque (jamais de texte provisoire).
- Écrit gestion/pages.json : inventaire des pages pour l'espace de gestion, avec la rubrique
  de chaque page (menus de l'onglet Pages) : balise <meta name="vc-section" content="...">
  émise par le build si présente, sinon déduite du chemin (voir section_of).
"""
import html, json, os, re, shutil, sys
from pathlib import Path

SITE = "https://vancappel.com/"
LANGS = ("fr", "en", "it", "ar")

WAIT = {
    "fr": dict(title="Page en cours de mise à jour · van Cappel", h1="Cette page est en cours de mise à jour.",
               p="Elle sera de nouveau accessible prochainement. Pour toute demande, écrivez-nous à",
               back="Retour à l'accueil", tag="Expertise avant acquisition"),
    "en": dict(title="Page being updated · van Cappel", h1="This page is being updated.",
               p="It will be available again shortly. For any enquiry, please write to",
               back="Back to the home page", tag="Pre-acquisition due diligence"),
    "it": dict(title="Pagina in aggiornamento · van Cappel", h1="Questa pagina è in aggiornamento.",
               p="Sarà di nuovo disponibile a breve. Per qualsiasi richiesta, scriveteci a",
               back="Torna alla pagina iniziale", tag="Perizia prima dell'acquisto"),
    "ar": dict(title="الصفحة قيد التحديث · van Cappel", h1="هذه الصفحة قيد التحديث.",
               p="ستكون متاحة مجددًا قريبًا. لأي استفسار، يُرجى مراسلتنا على",
               back="العودة إلى الصفحة الرئيسية", tag="استشارة قبل الشراء"),
}
MAIL = "contact@vancappel.com"

# Rubriques de l'onglet Pages. Une page peut imposer la sienne par <meta name="vc-section" content="...">.
SECTIONS = ("principales", "situations", "articles", "reserve", "legal", "autres")
# pages d'index d'une rubrique : affichées en tête de leur menu
HUBS = re.compile(r"^(dossiers|en/insights|it/dossier|ar/insights"
                  r"|situations-concretes|en/precedents|it/situazioni-concrete|ar/cases"
                  r"|reperes|en/guidance|it/guide|ar/guidance"
                  r"|transformer|en/alterations|it/trasformare|ar/alterations)\.html$")


def section_of(rel, text, reserve):
    if reserve:  # le manifeste est public : la rubrique d'une page en réserve ne dit rien de son contenu
        return "reserve"
    m = re.search(r'<meta name="vc-section" content="([a-z]+)"', text[:8000])
    if m and m.group(1) in SECTIONS:
        return m.group(1)
    name = rel.rsplit("/", 1)[-1]
    if name in ("index.html", "gulf.html"):
        return "principales"
    if re.match(r"(situations-concretes|en/precedents|it/situazioni-concrete|ar/cases)\.html$", rel) or re.match(r"(cas|case|caso)-", name):
        return "situations"
    if HUBS.match(rel) or re.match(r"(repere|guide|guida|transformer|alterations|trasformare)-", name):
        return "articles"
    if name in ("mentions-legales.html", "legal-notice.html", "note-legali.html"):
        return "legal"
    return "autres"


def lang_of(rel):
    first = rel.split("/", 1)[0]
    return first if first in ("en", "it", "ar") and "/" in rel else "fr"


def url_of(rel):
    return SITE + (rel[: -len("index.html")] if rel.endswith("index.html") else rel)


def waiting_page(rel):
    lang = lang_of(rel)
    t = WAIT[lang]
    depth = rel.count("/")
    up = "../" * depth
    home = up + ("" if lang == "fr" else lang + "/")
    home = home or "./"
    rtl = ' dir="rtl"' if lang == "ar" else ""
    font = "'Noto Naskh Arabic', serif" if lang == "ar" else "'Bodoni Moda', serif"
    return f"""<!DOCTYPE html>
<html lang="{lang}"{rtl}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(t['title'])}</title>
<meta name="robots" content="noindex, nofollow">
<link rel="icon" href="{up}img/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Bodoni+Moda:opsz,wght@6..96,400;6..96,500&family=Hanken+Grotesk:wght@300;400;500&family=Noto+Naskh+Arabic:wght@400;500&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0}}
html,body{{height:100%}}
body{{background:#f6f3ee;color:#1f2a30;font:300 17px/1.65 'Hanken Grotesk',system-ui,sans-serif;display:flex;flex-direction:column}}
header{{padding:28px 6vw;border-bottom:1px solid #e2dcd2}}
.mark{{color:#1f2a30;text-decoration:none;display:inline-flex;flex-direction:column}}
.mark b{{font:500 24px/1 'Bodoni Moda',serif;letter-spacing:.01em}}
.mark small{{font-size:11px;letter-spacing:.18em;text-transform:uppercase;color:#6b6359;margin-top:6px}}
main{{flex:1;display:flex;align-items:center;padding:8vh 6vw}}
.box{{max-width:640px}}
.rule{{width:56px;height:1px;background:#a8977f;margin-bottom:28px}}
h1{{font:400 clamp(30px,4.4vw,46px)/1.15 {font};margin-bottom:22px}}
p{{color:#4a555b;margin-bottom:34px}}
p a{{color:#1f2a30}}
.btn{{display:inline-block;border:1px solid #1f2a30;color:#1f2a30;padding:13px 26px;text-decoration:none;font-size:13px;letter-spacing:.14em;text-transform:uppercase}}
.btn:hover{{background:#1f2a30;color:#f6f3ee}}
footer{{padding:22px 6vw;font-size:13px;color:#6b6359;border-top:1px solid #e2dcd2}}
</style>
</head>
<body>
<header><a class="mark" href="{home}"><b>van Cappel</b><small>{html.escape(t['tag'])}</small></a></header>
<main><div class="box">
<div class="rule"></div>
<h1>{html.escape(t['h1'])}</h1>
<p>{html.escape(t['p'])} <a href="mailto:{MAIL}">{MAIL}</a>.</p>
<a class="btn" href="{home}">{html.escape(t['back'])}</a>
</div></main>
<footer>van Cappel</footer>
</body>
</html>
"""


RC_SLOT = re.compile(r'<p data-rcpro hidden></p>')
# couverture géographique : valeurs proposées par l'espace de gestion ; toute autre valeur est un texte libre affiché tel quel
COVER = {
    "france": dict(fr="France", en="France", it="Francia", ar="فرنسا"),
    "france_ue": dict(fr="France et Union européenne", en="France and the European Union", it="Francia e Unione europea", ar="فرنسا والاتحاد الأوروبي"),
    "monde_hors_usa_canada": dict(fr="monde entier, hors États-Unis et Canada", en="worldwide, excluding the United States and Canada",
                                  it="tutto il mondo, esclusi Stati Uniti e Canada", ar="جميع أنحاء العالم باستثناء الولايات المتحدة وكندا"),
    "monde": dict(fr="monde entier", en="worldwide", it="tutto il mondo", ar="جميع أنحاء العالم"),
}


def rc_text(rc, lang):
    """Phrase « assurance RC pro » de la page, ou None si la saisie est incomplète."""
    if not isinstance(rc, dict):
        return None
    ins, addr, pol, cov = (str(rc.get(k) or "").strip() for k in ("assureur", "adresse", "contrat", "couverture"))
    if not (ins and pol and cov):
        return None
    e = html.escape
    cov_t = COVER[cov][lang] if cov in COVER else cov
    if lang == "ar":
        b = lambda x: f'<bdi dir="ltr">{e(x)}</bdi>'
        who = b(ins) + (f"، {b(addr)}" if addr else "")
        cov_h = e(cov_t) if cov in COVER else b(cov_t)
        return f"تأمين المسؤولية المهنية: {who}، رقم الوثيقة {b(pol)}، النطاق الجغرافي للتغطية: {cov_h}."
    who = e(ins) + (f", {e(addr)}" if addr else "")
    return {"fr": f"Assurance de responsabilité civile professionnelle : {who}, contrat n° {e(pol)}, couverture géographique : {e(cov_t)}.",
            "en": f"Professional indemnity insurance: {who}, policy no. {e(pol)}, territorial cover: {e(cov_t)}.",
            "it": f"Assicurazione di responsabilità civile professionale: {who}, polizza n. {e(pol)}, copertura territoriale: {e(cov_t)}."}[lang]


def is_redirect(text):
    return 'http-equiv="refresh"' in text[:3000]


def main(pub, vault, out):
    pub, vault, out = Path(pub), Path(vault), Path(out)
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(pub, out, ignore=shutil.ignore_patterns(".git", ".github", "README.md"))

    reserve = set()
    pages_dir = vault / "pages"
    if pages_dir.is_dir():
        for f in pages_dir.rglob("*"):
            if f.is_file():
                rel = f.relative_to(pages_dir).as_posix()
                dst = out / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, dst)
                if rel.endswith(".html"):
                    reserve.add(rel)

    status_file = vault / "status.json"
    status = json.loads(status_file.read_text(encoding="utf-8")) if status_file.exists() else {}
    withdrawn = {p.lstrip("/") for p in status.get("withdrawn", [])}

    # éditeur du site : version « architecte » des mentions légales, conservée dans le dépôt privé
    editor = status.get("editor", "particulier")
    ed_dir = vault / "editeur"
    ed_files = [f for f in ed_dir.rglob("*.html")] if ed_dir.is_dir() else []
    if editor == "architecte":
        for f in ed_files:
            dst = out / f.relative_to(ed_dir)
            if dst.exists():  # ne remplace qu'une page publique existante
                shutil.copy2(f, dst)
    # une page en réserve n'est en ligne que si elle figure dans reserve_online (sécurité par défaut)
    withdrawn |= reserve - {p.lstrip("/") for p in status.get("reserve_online", [])}

    legal_file = vault / "legal.json"
    legal = json.loads(legal_file.read_text(encoding="utf-8")) if legal_file.exists() else {}
    rc_slots = 0

    home = (out / "index.html").read_text(encoding="utf-8")
    site_noindex = re.search(r'<meta name="robots" content="noindex', home) is not None

    # inventaire avant remplacement
    inventory = []
    for f in sorted(out.rglob("*.html")):
        rel = f.relative_to(out).as_posix()
        if rel == "404.html" or rel.startswith("gestion/") or rel.startswith("Pagespubliques/"):
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        if is_redirect(text):
            continue
        m = re.search(r"<title>(.*?)</title>", text, re.S)
        title = html.unescape(m.group(1).strip()) if m else rel
        title = re.sub(r"\s*[·|]\s*van Cappel\s*$", "", title)
        title = re.sub(r"^van Cappel\s*[·|]\s*", "", title)
        lm = re.search(r'<html[^>]*\blang="([a-z]{2})"', text)
        lang = lm.group(1) if lm and lm.group(1) in LANGS else lang_of(rel)
        alts = dict(re.findall(r'<link rel="alternate" hreflang="([a-z-]+)" href="([^"]+)"', text))
        group = alts.get("x-default") or alts.get("fr") or url_of(rel)
        if rel in reserve:  # le manifeste est public : aucun titre de page en réserve (qui peut nommer une personne)
            title = "Page en réserve"
        inventory.append(dict(path=rel, url=url_of(rel), lang=lang, title=title, group=group,
                              section=section_of(rel, text, rel in reserve), hub=bool(HUBS.match(rel)),
                              reserve=rel in reserve, withdrawn=rel in withdrawn))

    withdrawn_urls = {url_of(p) for p in withdrawn}

    # pages en retrait -> page d'attente ; autres pages -> nettoyage
    for f in out.rglob("*.html"):
        rel = f.relative_to(out).as_posix()
        if rel.startswith("gestion/"):
            continue
        if rel in withdrawn:
            f.write_text(waiting_page(rel), encoding="utf-8")
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        new = text
        if withdrawn_urls:
            new = re.sub(r'<link rel="alternate" hreflang="[a-z-]+" href="([^"]+)">\n?',
                         lambda m: "" if m.group(1) in withdrawn_urls else m.group(0), new)
        for p in withdrawn:
            # éléments simples marqués data-gate="chemin" (lien de menu, de pied de page...)
            new = re.sub(r'<(a|li|span|div|p)\b[^>]*\bdata-gate="%s"[^>]*>.*?</\1>' % re.escape(p), "", new, flags=re.S)
        # éléments data-gate dont la cible est en ligne : retirer l'attribut hidden posé par le build
        new = re.sub(r'<(a|li|span|div|p)\b([^>]*\bdata-gate="([^"]+)"[^>]*)>',
                     lambda m: m.group(0) if m.group(3) in withdrawn else "<%s%s>" % (m.group(1), re.sub(r"\s+hidden(?:=\"[^\"]*\")?(?=[\s>/]|$)", "", m.group(2))), new)
        if RC_SLOT.search(new):
            rc_slots += 1
            lm = re.search(r'<html[^>]*\blang="([a-z]{2})"', new)
            t = rc_text(legal.get("rc_pro"), lm.group(1) if lm and lm.group(1) in LANGS else lang_of(rel))
            new = RC_SLOT.sub(f"<p>{t}</p>" if t else "", new)
        if rel in reserve and site_noindex:
            new = re.sub(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="noindex, nofollow">', new)
        if new != text:
            f.write_text(new, encoding="utf-8")

    sm = out / "sitemap.xml"
    if sm.exists() and withdrawn_urls:
        s = sm.read_text(encoding="utf-8")
        s = re.sub(r"\s*<url><loc>([^<]+)</loc>.*?</url>", lambda m: "" if m.group(1) in withdrawn_urls else m.group(0), s, flags=re.S)
        s = re.sub(r'<xhtml:link rel="alternate" hreflang="[a-z-]+" href="([^"]+)"/>',
                   lambda m: "" if m.group(1) in withdrawn_urls else m.group(0), s)
        sm.write_text(s, encoding="utf-8")
    llms = out / "llms.txt"
    if llms.exists() and withdrawn_urls:
        lines = llms.read_text(encoding="utf-8").splitlines(keepends=True)
        llms.write_text("".join(l for l in lines if not any(u in l for u in withdrawn_urls if not u.endswith("/")) and
                                not any(re.search(re.escape(u) + r"[)\s]", l) for u in withdrawn_urls if u.endswith("/") and u != SITE)), encoding="utf-8")

    (out / "gestion").mkdir(exist_ok=True)
    (out / "gestion" / "pages.json").write_text(json.dumps(
        dict(site_noindex=site_noindex, editor=editor, editor_variant=bool(ed_files), rc_pro_slots=rc_slots, pages=inventory), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(inventory)} pages, {len(reserve)} en réserve, {len(withdrawn)} en retrait, noindex={site_noindex}, "
          f"éditeur={editor}{' (version architecte disponible)' if ed_files else ''}, emplacements RC pro={rc_slots} ({'rempli' if rc_text(legal.get('rc_pro'), 'fr') else 'vide'})")


if __name__ == "__main__":
    main(*sys.argv[1:4])
