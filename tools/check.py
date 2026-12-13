"""Offline cross-checks for Markdown, index, skill bundle, EPUB, HTML and Anki."""
import csv
import html
import re
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from build import ROOT, OUT, SKILL, read_chapter


def local_links(name, contents, exists):
    for url in re.findall(r'\]\(([^)]+)\)', contents):
        if url.startswith(('https://', 'http://', '#')):
            continue
        target = (Path(name).parent / url.split('#')[0]).resolve()
        assert exists(target), (name, url)


def main():
    for pattern in ['*.md','book/*.md','docs/*.md','skills/*/*.md']:
        for file in ROOT.glob(pattern):
            local_links(file, file.read_text(), Path.is_file)
    for folder in ['.claude/skills', '.agents/skills']:
        assert (ROOT / folder / SKILL.name / 'SKILL.md').samefile(SKILL / 'SKILL.md')
    for name in ('VERSION.txt', 'LICENSE', 'LICENSE-CODE'):
        assert (OUT / name).read_bytes() == (ROOT / name).read_bytes()
    guide = (OUT / 'index.html').read_text()
    assert '@@' not in guide
    paths = sorted((ROOT / 'book').glob('*.md'))
    chapters = [read_chapter(p) for p in paths]
    cards = [x for c in chapters for x in c['cards']]
    assert len(chapters) >= 40 and guide.count('<section id="ch-') == len(chapters)
    assert (ROOT / 'CLAUDE.md').is_symlink() and (ROOT / 'CLAUDE.md').samefile(ROOT / 'AGENTS.md')
    assert guide.count('<details id=') == len(cards)
    with (OUT / 'index.tsv').open() as f:
        rows = list(csv.reader(f, delimiter='\t'))[1:]
    with (OUT / 'anki.tsv').open() as f:
        notes = list(csv.reader((line for line in f if not line.startswith('#')), delimiter='\t'))
    assert len(cards) == len(notes) == len(rows)
    with ZipFile(OUT / 'guide.epub') as epub:
        assert epub.namelist()[0] == 'mimetype' and epub.getinfo('mimetype').compress_type == 0
        assert epub.read('mimetype') == b'application/epub+zip'
        for name in epub.namelist():
            if name != 'mimetype':
                ET.fromstring(epub.read(name))
        for i, c in enumerate(chapters, 1):
            page = epub.read(f'OEBPS/chapter-{i:03}.xhtml').decode()
            for card in c['cards']:
                assert html.escape(card['action']) in page
    for card, row, (front, back) in zip(cards, rows, notes, strict=True):
        assert card['id'] == row[0] and card['title'] == row[2]
        assert html.escape(card['title']) in front
        assert f'id="c-{card["id"]}"' in guide
        for key in ['action','cost','benefit','limit']:
            content = html.escape(card[key])
            assert content in guide and content in back, (card['id'],key)
    with ZipFile(OUT / 'life-decision-guide.zip') as archive:
        prefix = SKILL.name + '/references/'
        assert archive.read(SKILL.name + '/SKILL.md') == (SKILL / 'SKILL.md').read_bytes()
        assert archive.read(prefix + 'index.tsv') == (OUT / 'index.tsv').read_bytes()
        for p in paths + list((ROOT / 'docs').glob('*.md')) + [ROOT / 'VERSION.txt']:
            assert archive.read(prefix + p.relative_to(ROOT).as_posix()) == p.read_bytes()
        for name in archive.namelist():
            if name.endswith('.md'):
                local_links(ROOT / name, archive.read(name).decode(),
                            lambda path: path.relative_to(ROOT).as_posix() in archive.namelist())
    assert (OUT / 'guide.pdf').read_bytes().startswith(b'%PDF-')
    print(f'Проверено {len(cards)} карточек, {len(chapters)} глав и локальные ссылки.')


if __name__ == '__main__':
    main()
