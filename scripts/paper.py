"""Turns a paper's LaTeX into the Markdown body of src/content/papers/<slug>.md.

    python3 scripts/paper.py <main.tex> <refs.bib> <slug>

Needs pandoc. Numbers sections, figures and tables as LaTeX does and puts
the numbers into the text, because the web page has no LaTeX to count them;
citations become author-date with a reference list at the end. Keeps the
front matter of the existing file and replaces its body.
"""

import html
import re
import subprocess
import sys
from pathlib import Path

tex_path, bib, slug = sys.argv[1:4]
tex = Path(tex_path).read_text()
body = tex[tex.index('\\begin{abstract}') : tex.index('\\end{document}')]
body = body.replace('\\begin{abstract}', '\\section*{Abstract}').replace('\\end{abstract}', '')
body = body.replace('\\wpo', '⦃').replace('\\wpc', '⦄').replace('$\\mu$', 'µ')
# A paragraph heading is a bold lead-in, as in the PDF.
body = re.sub(r"\\paragraph\{([^}]*)\}", r"\\textbf{\1}", body)
# The licence line under the abstract is the page's own.
body = re.sub(r'\\begin\{center\}\\footnotesize This paper is licensed.*?\\end\{center\}', '', body, flags=re.S)

# Number sections, subsections, figures and tables in reading order.
numbers, section, sub, appendix = {}, 0, 0, False
counts = {'figure': 0, 'table': 0}
out, last = [], None
token = re.compile(r'\\appendix|\\(section|subsection)\{([^}]*)\}|\\begin\{(figure|table)\}|\\label\{([^}]*)\}')
pos = 0
for m in token.finditer(body):
    out.append(body[pos : m.start()])
    pos = m.end()
    if m.group(0) == '\\appendix':
        appendix, section = True, 0
        continue
    if m.group(1) == 'section':
        section, sub = section + 1, 0
        last = chr(64 + section) if appendix else str(section)
        name = 'Appendix ' + last if appendix else last
        out.append(f'\\section{{{name}~{m.group(2)}}}')
    elif m.group(1) == 'subsection':
        sub += 1
        last = f'{chr(64 + section) if appendix else section}.{sub}'
        out.append(f'\\subsection{{{last}~{m.group(2)}}}')
    elif m.group(3):
        counts[m.group(3)] += 1
        last = str(counts[m.group(3)])
        out.append(m.group(0))
    else:
        numbers[m.group(4)] = last
out.append(body[pos:])
body = ''.join(out)

# Captions get their number, references the number of their label.
body = re.sub(
    r'\\begin\{(figure|table)\}(.*?)\\caption\{',
    lambda m: m.group(0) + ('Figure' if m.group(1) == 'figure' else 'Table') + ' NUM: ',
    body,
    flags=re.S,
)
for kind in ('Figure', 'Table'):
    n = 0
    while f'{kind} NUM: ' in body:
        n += 1
        body = body.replace(f'{kind} NUM: ', f'{kind} {n}: ', 1)
body = re.sub(r'\\ref\{([^}]*)\}', lambda m: numbers[m.group(1)], body)

doc = '\\documentclass{article}\n\\begin{document}\n' + body + '\n\\end{document}\n'
md = subprocess.run(
    ['pandoc', '-f', 'latex', '-t', 'gfm', '--wrap=none', '--shift-heading-level-by=1', '--citeproc', '--bibliography', bib,
     '--metadata', 'link-citations=true', '--metadata', 'reference-section-title=References'],
    input=doc, capture_output=True, text=True, check=True,
).stdout

# A listing in a figure becomes a fenced code block with its caption below,
# as tables have theirs:
# raw HTML with blank lines inside would end the HTML block in Markdown.
def listing(match):
    code = html.unescape(match.group(1))
    caption = re.sub(r'</?code>', '`', match.group(2))
    caption = re.sub(r'</?em>', '*', caption)
    return f'```\n{code}\n```\n\n{html.unescape(caption)}'
md = re.sub(
    r'<figure[^>]*>\n<pre[^>]*><code>(.*?)</code></pre>\n<figcaption>(.*?)</figcaption>\n</figure>',
    listing, md, flags=re.S,
)

# The citation style capitalises a URL that begins a note.
md = md.replace('>Https://', '>https://')

target = Path(__file__).resolve().parent.parent / 'src/content/papers' / f'{slug}.md'
front = target.read_text().split('---', 2)
target.write_text('---' + front[1] + '---\n\n' + md)
print(target)
