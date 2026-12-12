#!/usr/bin/env python3
"""Build the static homepage from its template and content files."""

import json
from datetime import date
from html import escape
from pathlib import Path
from string import Template


SITE_ROOT = Path(__file__).resolve().parent
PUBLICATION_ROW = Template("""          <li>
            <div class="pub-row">
              <div class="col-sm-3 abbr" style="position: relative;padding-right: 15px;padding-left: 15px;">
                $image
              </div>
              <div class="col-sm-9" style="position: relative;padding-right: 15px;padding-left: 20px;">
                <div class="title"><a href="$url">$title</a></div>
                <div class="author">$authors</div>
                <div class="periodical"><em>$venue</em></div>
                <div class="links">$pdf</div>
              </div>
            </div>
          </li>

          <br />""")


def load_content(section):
    path = SITE_ROOT / "content" / f"{section}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def render_text(entry):
    text = entry["text"]
    link = entry.get("link")
    if not link:
        return escape(text)

    before, label, after = text.partition(link["text"])
    if not label:
        raise ValueError(f"Link text {link['text']!r} is missing from {text!r}")
    url = escape(link["url"])
    return f'{escape(before)}<a href="{url}">{escape(label)}</a>{escape(after)}'


def list_items(items):
    return "\n".join(f"        <li>{item}</li>" for item in items)


def render_news(entries):
    dated_entries = [(date.fromisoformat(entry["date"] + "-01"), entry) for entry in entries]
    return list_items(
        f"<strong>[{month.month}/{month.year}]</strong> {render_text(entry)}"
        for month, entry in sorted(dated_entries, key=lambda item: item[0], reverse=True)
    )


def render_playground(entries):
    return "\n".join(
        f'        <a href="{escape(entry["url"])}"><b>{escape(entry["name"])}</b>'
        f' - {escape(entry["description"])}</a>'
        for entry in entries
    )


def render_publication(entry, profile_name):
    authors = ", ".join(
        f"<strong>{escape(author)}</strong>" if author.lstrip("*") == profile_name else escape(author)
        for author in entry["authors"]
    )
    image = ""
    if entry.get("image"):
        image = f'<img src="{escape(entry["image"])}" class="teaser img-fluid z-depth-1" style="width=100;height=40%" />'
    pdf = ""
    if entry.get("pdf"):
        pdf = (
            f'<a href="{escape(entry["pdf"])}" class="btn btn-sm z-depth-0"'
            ' role="button" target="_blank" style="font-size:12px;">PDF</a>'
        )
    return PUBLICATION_ROW.substitute(
        title=escape(entry["title"]),
        url=escape(entry["url"]),
        authors=authors,
        venue=escape(entry["venue"]),
        image=image,
        pdf=pdf,
    )


def main():
    profile = load_content("profile")
    template = Template((SITE_ROOT / "homepage.html.template").read_text(encoding="utf-8"))
    homepage = template.substitute(
        {key: escape(value) for key, value in profile.items()},
        about="\n".join(f"      <p>{render_text(entry)}</p>" for entry in load_content("about")),
        research_interests=list_items(
            f'<strong>{escape(entry["label"])}:</strong> {escape(entry["text"])}'
            for entry in load_content("research-interests")
        ),
        news=render_news(load_content("news")),
        patents=list_items(escape(citation) for citation in load_content("patents")),
        publications="\n\n".join(
            render_publication(entry, profile["name"]) for entry in load_content("publications")
        ),
        awards=list_items(
            f'<strong>[{entry["year"]:d}]</strong> {escape(entry["text"])}'
            for entry in load_content("awards")
        ),
        playground=render_playground(load_content("playground")),
    )
    (SITE_ROOT / "index.html").write_text(homepage, encoding="utf-8")
    print("Generated index.html")


if __name__ == "__main__":
    main()
