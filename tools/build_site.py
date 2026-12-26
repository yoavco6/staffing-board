"""Build the GitHub Pages copy of the staffing board.

Input : the board page as saved from the Claude artifact (index.html with its data embedded).
Output: <out_dir>/index.html (read-only public snapshot, not indexed by search engines) and <out_dir>/.nojekyll

Usage: python -I build_site.py <artifact index.html> <out_dir>
"""
import json, os, re, sys
from datetime import datetime, timezone

src_path, out_dir = sys.argv[1], sys.argv[2]
html = open(src_path, encoding='utf-8').read()


def rep(old, new):
    global html
    n = html.count(old)
    if n != 1:
        raise SystemExit(f'expected exactly 1 match, found {n}: {old[:80]!r}')
    html = html.replace(old, new)


# --- head: keep the public copy out of search results ---
rep('<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>',
    '<meta name="viewport" content="width=device-width, initial-scale=1">\n<meta name="robots" content="noindex, nofollow, noarchive">\n<title>')

# --- app: a static snapshot. No Claude connection, no saving, always shows the published data ---
rep("const IN_ARTIFACT = /^https?:$/.test(location.protocol);",
    "const IN_ARTIFACT = false;   /* GitHub Pages copy: a read-only snapshot of the shared board */\nconst STATIC_SITE = true;")
rep("if (!IN_ARTIFACT) { try { const x = JSON.parse(localStorage.getItem(STORE_KEY));",
    "if (!IN_ARTIFACT && !STATIC_SITE) { try { const x = JSON.parse(localStorage.getItem(STORE_KEY));")
rep("if (!IN_ARTIFACT) localStorage.setItem(STORE_KEY, JSON.stringify(store));",
    "if (!IN_ARTIFACT && !STATIC_SITE) localStorage.setItem(STORE_KEY, JSON.stringify(store));")
rep("if (!IN_ARTIFACT) { setSync('local'); return; }",
    "if (!IN_ARTIFACT) { setSync(STATIC_SITE ? 'static' : 'local'); return; }")
rep("} else setSync('local');",
    "} else setSync(STATIC_SITE ? 'static' : 'local');")
rep("    local: ['ok', 'נשמר אוטומטית בדפדפן הזה',",
    "    static: ['wait', `עותק לצפייה${when ? ' · עודכן' + when.slice(2) : ''}`, 'זה עותק לצפייה של הבורד. אפשר לשחק איתו, אבל השינויים לא נשמרים – בטעינה מחדש חוזרים לגרסה המפורסמת.'],\n"
    "    local: ['ok', 'נשמר אוטומטית בדפדפן הזה',")
# the label shows when this copy was updated, not when the board's data was last edited
rep("savedAt = EMB && EMB.savedAt ? new Date(EMB.savedAt) : null;",
    "savedAt = EMB && EMB.builtAt ? new Date(EMB.builtAt) : null;")

# --- data: mark the snapshot ---
m = re.search(r'(<script id="board-data" type="application/json">)(.*?)(</script>)', html, re.S)
if not m or not m.group(2).strip():
    raise SystemExit('no embedded board data found')
data = json.loads(m.group(2))
if not (data.get('store') or {}).get('scenarios'):
    raise SystemExit('embedded board data has no scenarios')
data['site'] = 'github-pages'
data['builtAt'] = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
blob = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
html = html[:m.start(2)] + blob + html[m.end(2):]

os.makedirs(out_dir, exist_ok=True)
with open(os.path.join(out_dir, 'index.html'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(html)
open(os.path.join(out_dir, '.nojekyll'), 'w').close()
print('built', os.path.join(out_dir, 'index.html'), len(html), 'chars; data saved at', data.get('savedAt'), '; copy built at', data['builtAt'])
