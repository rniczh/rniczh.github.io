#!/bin/bash

set -e  # Exit on error

cd "$(dirname "$0")"

# echo "Adding responsive CSS patches..."
# python3 patch_blog_responsive.py
# echo ""

echo "Generating homepage..."
python3 generate_homepage.py
echo ""

echo "Generating RSS feed..."
python3 generate_rss.py
echo ""

echo "Checking git status..."
git status
echo ""
