#!/bin/bash

# Preview the RSS feed locally.

echo "================================"
echo "  RSS Feed Local Preview"
echo "================================"
echo ""

# Check that the feed has been generated.
if [ ! -f "feed.xml" ]; then
    echo "feed.xml not found. Run python3 generate_rss.py first."
    exit 1
fi

echo "RSS Feed Summary:"
echo "-----------------------------------"
echo ""

# Show the feed title.
TITLE=$(grep -m 1 "<title>" feed.xml | sed 's/.*<title>\(.*\)<\/title>.*/\1/')
echo "Title: $TITLE"

# Show the feed description.
DESC=$(grep -m 1 "<description>" feed.xml | sed 's/.*<description>\(.*\)<\/description>.*/\1/')
echo "Description: $DESC"

# Count the articles in the feed.
ITEM_COUNT=$(grep -c "<item>" feed.xml)
echo "Articles: $ITEM_COUNT"

echo ""
echo "-----------------------------------"
echo ""
echo "Starting local server..."
echo ""
echo "Feed URL: http://localhost:8000/feed.xml"
echo ""
echo "Test in:"
echo "  - Browser: http://localhost:8000/feed.xml"
echo "  - RSS reader: Add http://localhost:8000/feed.xml"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Start the HTTP server.
python3 -m http.server 8000

