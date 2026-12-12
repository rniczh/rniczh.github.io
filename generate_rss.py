#!/usr/bin/env python3
"""
RSS Feed Generator for Blog
Scan blog articles and generate an RSS feed.
"""

import os
import re
from datetime import datetime
from pathlib import Path
from html.parser import HTMLParser
from zoneinfo import ZoneInfo


class HTMLTextExtractor(HTMLParser):
    """Extract text content from HTML"""
    def __init__(self):
        super().__init__()
        self.text = []
        self.in_script = False
        self.in_style = False

    def handle_starttag(self, tag, attrs):
        if tag in ['script', 'style']:
            self.in_script = True

    def handle_endtag(self, tag):
        if tag in ['script', 'style']:
            self.in_script = False

    def handle_data(self, data):
        if not self.in_script and not self.in_style:
            self.text.append(data.strip())

    def get_text(self):
        return ' '.join(filter(None, self.text))


def extract_article_info(html_file):
    """Extract article metadata from an HTML file."""
    try:
        with open(html_file, 'r', encoding='utf-8') as f:
            content = f.read()

        # Extract the title from the first <h1> element.
        title_match = re.search(r'<h1[^>]*>(.*?)</h1>', content, re.DOTALL)
        if not title_match:
            return None

        title = re.sub(r'<[^>]+>', '', title_match.group(1)).strip()

        # Look for the publication date in a paragraph.
        date_match = re.search(r'<p>([A-Z][a-z]+ \d{1,2}, \d{4})</p>', content)
        pub_date = None
        toronto_tz = ZoneInfo("America/Toronto")

        if date_match:
            try:
                date_str = date_match.group(1)
                # Set the publication time to noon in Toronto.
                naive_date = datetime.strptime(date_str, '%B %d, %Y')
                pub_date = naive_date.replace(hour=12, minute=0, second=0, tzinfo=toronto_tz)
            except:
                pass

        # Fall back to the file modification time in Toronto.
        if not pub_date:
            pub_date = datetime.fromtimestamp(html_file.stat().st_mtime, tz=toronto_tz)

        # Extract the first image.
        first_image = ""
        img_match = re.search(r'<img[^>]+src=["\']([^"\']+)["\'][^>]*>', content)
        if img_match:
            img_src = img_match.group(1)
            # Convert relative image paths to absolute URLs.
            if img_src.startswith('media/'):
                img_src = f"https://rniczh.github.io/blog/{html_file.parent.name}/{img_src}"
            elif img_src.startswith('./'):
                img_src = f"https://rniczh.github.io/blog/{html_file.parent.name}/{img_src[2:]}"
            elif not img_src.startswith('http'):
                img_src = f"https://rniczh.github.io/blog/{html_file.parent.name}/{img_src}"

            # Read the image alt text or use the article title.
            alt_match = re.search(r'alt=["\']([^"\']*)["\']', img_match.group(0))
            alt_text = alt_match.group(1) if alt_match else title

            first_image = f'<img src="{img_src}" alt="{alt_text}" style="max-width:100%;height:auto;" /><br/><br/>'

        # Extract the description from the first paragraph or blockquote.
        desc_match = re.search(r'<(?:p|blockquote)[^>]*>(.*?)</(?:p|blockquote)>', content, re.DOTALL)
        description = ""
        if desc_match:
            desc_html = desc_match.group(1)
            # Strip HTML tags.
            description = re.sub(r'<[^>]+>', ' ', desc_html)
            description = re.sub(r'\s+', ' ', description).strip()
            # Limit the description to 300 characters.
            if len(description) > 300:
                description = description[:297] + "..."

        # Prepend the image to the description.
        if first_image:
            description = first_image + description

        # Build the article URL from its directory name.
        article_dir = html_file.parent.name
        url = f"https://rniczh.github.io/blog/{article_dir}/index.html"

        return {
            'title': title,
            'url': url,
            'description': description,
            'pub_date': pub_date,
            'file_path': html_file
        }

    except Exception as e:
        print(f"Failed to extract info from {html_file}: {e}")
        return None


def generate_rss(articles, output_file):
    """Write the articles as an RSS XML feed."""

    # RSS header
    rss_content = '''<?xml version="1.0" encoding="UTF-8" ?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
    <title>Hong-Sheng Zheng's Blog</title>
    <link>https://rniczh.github.io/blog/</link>
    <description>rniczh.github.io/blog: A leisurely afternoon stroll</description>
    <language>en-us</language>
    <atom:link href="https://rniczh.github.io/feed.xml" rel="self" type="application/rss+xml" />
    <lastBuildDate>{build_date}</lastBuildDate>
'''

    # Add one RSS item per article.
    for article in articles:
        # Format the publication date with its time zone offset.
        pub_date_rfc822 = article['pub_date'].strftime('%a, %d %b %Y %H:%M:%S %z')

        item = f'''
    <item>
        <title>{escape_xml(article['title'])}</title>
        <link>{article['url']}</link>
        <guid>{article['url']}</guid>
        <description>{escape_xml(article['description'])}</description>
        <pubDate>{pub_date_rfc822}</pubDate>
    </item>
'''
        rss_content += item

    # Use the Toronto time zone for the feed build date.
    toronto_tz = ZoneInfo("America/Toronto")
    build_date = datetime.now(toronto_tz).strftime('%a, %d %b %Y %H:%M:%S %z')
    rss_content = rss_content.format(build_date=build_date)
    rss_content += '''
</channel>
</rss>
'''

    # Write the feed file.
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(rss_content)

    print(f"RSS feed generated: {output_file}")


def escape_xml(text):
    """Escape XML special characters."""
    return (text
            .replace('&', '&amp;')
            .replace('<', '&lt;')
            .replace('>', '&gt;')
            .replace('"', '&quot;')
            .replace("'", '&apos;'))


def main():
    """Scan the blog and write its RSS feed."""
    script_dir = Path(__file__).parent
    blog_dir = script_dir / "blog"
    output_file = script_dir / "feed.xml"

    if not blog_dir.exists():
        print(f"Cannot find blog directory: {blog_dir}")
        return

    print("Scanning blog articles...")

    # Scan blog article directories.
    articles = []
    for root, _, files in os.walk(blog_dir):
        if root == str(blog_dir):
            continue

        if "index.html" in files:
            html_file = Path(root) / "index.html"

            # Check whether Quarkdown generated the article.
            try:
                with open(html_file, 'r', encoding='utf-8') as f:
                    preview = f.read(3000)
                    if 'quarkdown' not in preview:
                        continue
            except:
                continue

            article_info = extract_article_info(html_file)
            if article_info:
                articles.append(article_info)
                print(f"   {article_info['title']}")

    if not articles:
        print("No blog articles found")
        return

    # Sort articles by publication date, newest first.
    articles.sort(key=lambda x: x['pub_date'], reverse=True)

    print(f"\nFound {len(articles)} article(s)")

    # Write the RSS feed.
    generate_rss(articles, output_file)

    print("\nRSS feed generation complete!")
    print(f"   Feed URL: https://rniczh.github.io/feed.xml")


if __name__ == "__main__":
    main()

