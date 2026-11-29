# Hithalaga-Auto — හිත ළඟ

Graph API Page ID: 1371704352702823. Twelve scheduled daily slots (six photo posts and six reels), subject to runner availability, valid token, and available suitable reusable photos.

Editorial: curated posts.json first; offline editorial.py generates up to 3024 template combinations, with exact published-text hashes excluded. The fallback pool is finite and may contain similar phrases; it is not an unlimited AI writer. Replenish curated text periodically. No external paid text API is required.

Images: Wikimedia Commons public-domain/compatible attributed photos matched by theme. Music: owner-cleared tracks or original instrumental; no narration. No automatic access to Meta's licensed song library.

Setup: keep FACEBOOK_PAGE_ACCESS_TOKEN in Actions secrets; use supported GRAPH_API_VERSION. Page ID verification remains enabled. See Actions logs and published.json for publication records. New renderer and expanded schedule require live verification.
