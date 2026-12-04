WEAK_SITES = ["facebook.com", "instagram.com", "tiktok.com",
              "pinterest.com", "youtube.com", "reddit.com", "x.com"]

MIN_GOOD_SOURCES = 6


def is_weak(url):
    return any(site in url for site in WEAK_SITES)


def filter_sources(sources):
    good = [s for s in sources if not is_weak(s["url"])]
    print(f"Checker: kept {len(good)} of {len(sources)} sources")
    return good