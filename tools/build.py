"""Rebuild the offline reader, catalogue, editions and portable skill from book/."""
import html
import re
import shutil
from collections import Counter
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from editions import build_editions

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'downloads'
SKILL = ROOT / 'skills/life-decision-guide'
VERSION = (ROOT / 'VERSION.txt').read_text().strip().split(' · ')[-1]
LABELS = {'action': 'Что делать', 'cost': 'Затраты', 'benefit': 'Польза',
          'limit': 'Ограничения', 'source': 'Основание'}
LINK = re.compile(r'\[([^\]]+)\]\((https?://[^\s()]+)\)')
esc = html.escape


def read_chapter(path):
    lines = [line.strip() for line in path.read_text().splitlines() if line.strip()]
    num = path.name[:2]
    if not lines[0].startswith(f'# {num}. ') or not lines[1].endswith('?'):
        raise ValueError(f'{path}: нужен заголовок и вопрос')
    chapter = dict(num=num, title=lines[0][6:], question=lines[1], file=path.name, cards=[])
    for i in range(2, len(lines), 6):
        ident = f'{num}.{len(chapter["cards"])+1}'
        prefix = f'### {ident.split(".")[1]}. '
        if not lines[i].startswith(prefix) or i+5 >= len(lines):
            raise ValueError(f'{ident}: {lines[i]}')
        card = {'id': ident, 'title': lines[i][len(prefix):]}
        for k, (key, label) in enumerate(LABELS.items(), 1):
            prefix = f'- **{label}** '
            if not lines[i+k].startswith(prefix) or not lines[i+k][len(prefix):]:
                raise ValueError(f'{ident}: {lines[i+k]}')
            card[key] = lines[i+k][len(prefix):]
        source = card.pop('source')
        card['grade'] = source[0]
        card['sources'] = LINK.findall(source)
        if not card['sources'] or not re.fullmatch(r'[ABC](?: · )+', LINK.sub('', source)):
            raise ValueError(f'{ident}: {source}')
        chapter['cards'].append(card)
    if not chapter['cards']:
        raise ValueError(path)
    return chapter


def counted(n, one, few, many):
    word = many
    if not 11 <= n % 100 <= 14:
        if n % 10 == 1:
            word = one
        elif 2 <= n % 10 <= 4:
            word = few
    return f'{n} {word}'


def reader(chapters, checks, summary):
    sections = []
    options = []
    toc = []
    for c in chapters:
        name = esc(c['num'] + '. ' + c['title'])
        options.append(f'<option value="{c["num"]}">{name}</option>')
        toc.append(f'<a href="#ch-{c["num"]}">{name}</a>')
        cards = []
        for x in c['cards']:
            refs = ' · '.join(f'<a href="{esc(url)}">{esc(t)}</a>' for t, url in x['sources'])
            ident, grade = x['id'], x['grade']
            cards.append(f'''<details id="c-{ident}" data-grade="{grade}">
<summary><span class="id">{ident}</span><span>{esc(x["title"])}</span><span class="grade {grade}">{grade}</span></summary>
<div class="body"><p>{esc(x["action"])}</p>
<dl><dt>Затраты</dt><dd>{esc(x["cost"])}</dd><dt>Польза</dt><dd>{esc(x["benefit"])}</dd>
<dt>Ограничения</dt><dd>{esc(x["limit"])}</dd></dl>
<div class="refs">{refs}</div><a class="perma" href="#c-{ident}">Ссылка на совет {ident}</a></div></details>''')
        sections.append(f'''<section id="ch-{c["num"]}"><h2>{name}</h2><p>{esc(c["question"])}</p>{''.join(cards)}</section>''')
    page = (ROOT / 'tools/reader.html').read_text()
    fields = dict(CONTENT='\n'.join(sections), OPTIONS=''.join(options), TOC=''.join(toc),
                  VERSION=VERSION, SUMMARY=summary,
                  CHECKS=''.join(f'<label><input type="checkbox" value="{i}"><span>{esc(q)}</span></label>' for i,q in checks))
    for key, value in fields.items():
        page = page.replace('@@'+key+'@@', value)
    (OUT / 'index.html').write_text(page)
    shutil.copyfile(ROOT / 'tools/selfcheck.html', OUT / 'selfcheck.html')


def package():
    with ZipFile(OUT / 'life-decision-guide.zip', 'w') as archive:
        files = [ROOT / f for f in ('VERSION.txt','LICENSE','LICENSE-CODE')]
        files += sorted((ROOT / 'book').glob('*.md')) + sorted((ROOT / 'docs').glob('*.md'))
        def add(name, data):
            archive.writestr(ZipInfo('life-decision-guide/'+name), data, compress_type=ZIP_DEFLATED)

        add('SKILL.md', (SKILL / 'SKILL.md').read_bytes())
        add('references/index.tsv', (OUT / 'index.tsv').read_bytes())
        # The portable book has no repository navigation or download instructions.
        readme = (ROOT / 'README.md').read_text()
        readme = re.sub(r'<!-- repo-only -->.*?<!-- /repo-only -->', '', readme, flags=re.S)
        add('references/README.md', readme.encode())
        for p in files:
            add('references/' + p.relative_to(ROOT).as_posix(), p.read_bytes())


def main():
    chapters = [read_chapter(p) for p in sorted((ROOT / 'book').glob('*.md'))]
    if not chapters or [c['num'] for c in chapters] != [f'{i:02}' for i in range(1,len(chapters)+1)]:
        raise ValueError('Нумерация глав должна начинаться с 01 и идти без пропусков и повторов')
    cards = [x for c in chapters for x in c['cards']]
    checks = [line.split(' ', 1) for line in (ROOT / 'tools/checks.txt').read_text().splitlines()]
    if not {i for i,q in checks} <= {x['id'] for x in cards}:
        raise ValueError('В самопроверке есть неизвестный совет')
    OUT.mkdir(exist_ok=True)
    for name in ('VERSION.txt', 'LICENSE', 'LICENSE-CODE'):
        shutil.copyfile(ROOT / name, OUT / name)
    stats = Counter(x['grade'] for x in cards)
    toc = ['| Вопрос | Глава |', '| --- | --- |']
    index = ['Номер\tГлава\tСовет\tОснование\tФайл']
    for c in chapters:
        toc.append(f'| {c["question"]} | [{c["num"]}. {c["title"]}](book/{c["file"]}) |')
        for x in c['cards']:
            index.append('\t'.join([x['id'], c['title'], x['title'], x['grade'], 'book/'+c['file']]))
    (OUT / 'index.tsv').write_text('\n'.join(index)+'\n')
    readme = ROOT / 'README.md'
    summary = counted(len(chapters), 'глава', 'главы', 'глав') + ' · ' + counted(len(cards), 'совет', 'совета', 'советов')
    questions = counted(len(checks), 'вопрос', 'вопроса', 'вопросов')
    intro = f'**{summary} · {questions} для самопроверки**\n\nВерсия {VERSION} · ' + ' · '.join(f'{g} — {stats[g]}' for g in 'ABC')
    text = readme.read_text()
    for key, body in [('stats', intro), ('toc', '\n'.join(toc))]:
        marker = f'<!-- {key} -->'
        before, _, after = text.split(marker)
        text = before + marker + '\n' + body + '\n' + marker + after
    readme.write_text(text)
    reader(chapters, checks, summary)
    build_editions(chapters, OUT)
    package()
    print(intro)


if __name__ == '__main__':
    main()
