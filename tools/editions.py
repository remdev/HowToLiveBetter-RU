"""Deterministic EPUB 3 and Anki exports for parsed guide chapters.

The TSV contains two HTML fields per note (front and back), with a header
understood by recent Anki versions. Import it as a Basic note type with HTML
enabled. The caller supplies plain text and source title/URL pairs.
"""

from __future__ import annotations

import csv
import html
import io
from pathlib import Path
import zipfile


_XML_DECL = '<?xml version="1.0" encoding="utf-8"?>\n'
_XHTML_START = (
    _XML_DECL
    + '<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="ru" lang="ru">'
)
_ATTRIBUTION = (
    'Вдохновлено проектом <a href="https://github.com/eternity4719/HowToLiveBetter">'
    'eternity4719/HowToLiveBetter</a>. Адаптация распространяется на условиях '
    '<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. '
    'Материал адаптирован для русскоязычных читателей.'
)


def _escape(value: object) -> str:
    return html.escape(str(value), quote=True)


def _sources(card: dict) -> str:
    return ', '.join(
        f'<a href="{_escape(url)}">{_escape(title)}</a>'
        for title, url in card['sources']
    )


def _card_html(card: dict) -> str:
    labels = (
        ('Что делать', 'action'),
        ('Затраты', 'cost'),
        ('Польза', 'benefit'),
        ('Ограничения', 'limit'),
    )
    entries = ''.join(
        f'<li><strong>{label}</strong> {_escape(card[key])}</li>'
        for label, key in labels
    )
    entries += (
        f'<li><strong>Основание</strong> {_escape(card["grade"])} · '
        f'{_sources(card)}</li>'
    )
    return (
        f'<section><h2>{_escape(card["id"])}. {_escape(card["title"])}</h2>'
        f'<ul>{entries}</ul></section>'
    )


def _document(title: str, body: str) -> bytes:
    return (
        _XHTML_START + f'<head><title>{_escape(title)}</title></head>'
        f'<body>{body}</body></html>'
    ).encode('utf-8')


def _zip_write(archive: zipfile.ZipFile, name: str, data: bytes, *, stored: bool = False) -> None:
    info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    archive.writestr(info, data, compress_type=info.compress_type, compresslevel=None if stored else 9)


def build_editions(chapters: list[dict], output: Path) -> None:
    """Write guide.epub and anki.tsv to an existing directory.

    Chapter order and card order are preserved. Text is escaped as plain text,
    so source content cannot accidentally become markup. The inputs are not
    modified. A fixed ZIP timestamp and fixed publication metadata make output
    reproducible for identical input on the same Python/zlib implementation.
    """
    output = Path(output)
    if not output.is_dir():
        raise ValueError(f'Output directory does not exist: {output}')

    version = (Path(__file__).resolve().parents[1] / 'VERSION.txt').read_text().strip().split(' · ')[-1]
    chapter_files = [f'chapter-{i:03d}.xhtml' for i in range(1, len(chapters) + 1)]
    navigation = ''.join(
        f'<li><a href="{name}">{_escape(chapter["num"])}. '
        f'{_escape(chapter["title"])}</a></li>'
        for chapter, name in zip(chapters, chapter_files)
    )
    nav = _document(
        'Содержание',
        '<nav xmlns:epub="http://www.idpf.org/2007/ops" epub:type="toc" '
        'id="toc"><h1>Как жить лучше в России</h1><p>При угрозе жизни в РФ звоните 112. Для скорой помощи — 103.</p><p>A — закон или руководство. B — разъяснение или исследование. C — практический приём.</p><h2>Содержание</h2><ol>' + navigation
        + '<li><a href="attribution.xhtml">Об источнике и лицензии</a></li>'
        '</ol></nav>',
    )
    attribution = _document('Об источнике и лицензии', '<h1>Об источнике и лицензии</h1><p>' + _ATTRIBUTION + '</p>')
    manifest = ''.join(
        f'<item id="chapter-{i}" href="{name}" media-type="application/xhtml+xml"/>'
        for i, name in enumerate(chapter_files, 1)
    )
    spine = ''.join(f'<itemref idref="chapter-{i}"/>' for i in range(1, len(chapters) + 1))
    package = (
        _XML_DECL
        + '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="book-id" xml:lang="ru">'
        '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
        '<dc:identifier id="book-id">urn:howtolivebetter:ru:guide</dc:identifier>'
        '<dc:title>Как жить лучше в России</dc:title><dc:language>ru</dc:language>'
        '<dc:source>https://github.com/eternity4719/HowToLiveBetter</dc:source>'
        '<dc:rights>CC BY 4.0: https://creativecommons.org/licenses/by/4.0/</dc:rights>'
        f'<meta property="dcterms:modified">{version}T00:00:00Z</meta>'
        '</metadata><manifest>'
        '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
        '<item id="attribution" href="attribution.xhtml" media-type="application/xhtml+xml"/>'
        + manifest + '</manifest><spine><itemref idref="nav"/>' + spine
        + '<itemref idref="attribution"/></spine></package>'
    ).encode('utf-8')
    container = (
        _XML_DECL
        + '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">'
        '<rootfiles><rootfile full-path="OEBPS/content.opf" '
        'media-type="application/oebps-package+xml"/></rootfiles></container>'
    ).encode('utf-8')

    with zipfile.ZipFile(output / 'guide.epub', 'w') as archive:
        _zip_write(archive, 'mimetype', b'application/epub+zip', stored=True)
        _zip_write(archive, 'META-INF/container.xml', container)
        _zip_write(archive, 'OEBPS/content.opf', package)
        _zip_write(archive, 'OEBPS/nav.xhtml', nav)
        _zip_write(archive, 'OEBPS/attribution.xhtml', attribution)
        for chapter, name in zip(chapters, chapter_files):
            heading = f'{chapter["num"]}. {chapter["title"]}'
            body = f'<h1>{_escape(heading)}</h1><p>{_escape(chapter["question"])}</p>'
            body += ''.join(_card_html(card) for card in chapter['cards'])
            _zip_write(archive, 'OEBPS/' + name, _document(heading, body))

    with (output / 'anki.tsv').open('w', encoding='utf-8', newline='') as stream:
        stream.write('#separator:tab\n#html:true\n#notetype:Basic\n#columns:Front\tBack\n')
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        for chapter in chapters:
            for card in chapter['cards']:
                front = f'<b>{_escape(card["id"])}. {_escape(card["title"])}</b><br>{_escape(chapter["question"])}'
                back = _card_html(card) + '<p>' + _ATTRIBUTION + '</p>'
                # Anki's line-oriented text importer expects each note on one line.
                front = front.replace('\r', ' ').replace('\n', '<br>').replace('\t', ' ')
                back = back.replace('\r', ' ').replace('\n', '<br>').replace('\t', ' ')
                writer.writerow((front, back))
