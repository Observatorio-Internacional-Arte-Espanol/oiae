"""Ejecutar desde la raíz: python configurar_url.py https://TU-USUARIO.github.io/"""
import sys, json, re
from pathlib import Path
from urllib.parse import urlparse
from xml.sax.saxutils import escape
if len(sys.argv) != 2:
    raise SystemExit("Uso: python configurar_url.py https://TU-USUARIO.github.io/")
base = sys.argv[1].rstrip("/") + "/"
u = urlparse(base)
if u.scheme != "https" or not u.hostname or u.query or u.fragment or u.username or u.password:
    raise SystemExit("Introduce una dirección HTTPS pública y válida, sin parámetros.")
root = Path(__file__).resolve().parent
html = (root / "index.html").read_text(encoding="utf-8")
html = re.sub(r'^<link rel="canonical"[^\n]*\n', '', html, flags=re.M)
html = re.sub(r'^<meta property="og:url"[^\n]*\n', '', html, flags=re.M)
safe = escape(base, {'"': '&quot;'})
html = html.replace('</head>', f'<link rel="canonical" href="{safe}">\n<meta property="og:url" content="{safe}">\n</head>')
def structured(match):
    obj = json.loads(match[2]); obj["url"] = base
    return match[1] + json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c") + match[3]
html = re.sub(r'(<script type="application/ld\+json" id="structured-data">)(.*?)(</script>)', structured, html, flags=re.S)
(root/"index.html").write_text(html,encoding="utf-8")
(root/"sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>'+escape(base)+'</loc></url></urlset>\n',encoding="utf-8")
(root/"robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: "+base+"sitemap.xml\n",encoding="utf-8")
print("Dirección, datos estructurados y sitemap configurados:",base)
