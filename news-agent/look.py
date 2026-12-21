import feedparser

feed = feedparser.parse('https://feeds.feedburner.com/geeknews-feed')
entry = feed.entries[0]
print(entry.title, entry.link, entry.updated, entry.summary[:100])