"""Publish only explicitly selected web assets, never local records or credentials."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
output = ROOT / 'public'
output.mkdir(exist_ok=True)
web = ROOT / 'bawk-connected' / 'website' / 'dist'
for name in ('app.js', 'supervisor.js', 'style.css', 'notes.html', 'notes.js'):
    content = (web / name).read_text()
    if name == 'notes.html':
        content = content.replace('href="/"', 'href="/app"')
    (output / name).write_text(content)
app = (web / 'index.html').read_text()
app = app.replace('href="./style.css"', 'href="/style.css"').replace('src="./', 'src="/')
app = app.replace('on this Mac.', 'in your workspace.')
app = app.replace('The first account created on this Mac receives the existing clients. Later accounts start with an empty workspace.', 'Your new account starts with an empty workspace.')
(output / 'app.html').write_text(app)
for source in (ROOT / 'web').iterdir():
    if source.is_file():
        shutil.copyfile(source, output / source.name)
print('Built public homepage and supervisor workspace.')
