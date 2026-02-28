IMMUTABLE_CACHE = "public, max-age=31536000, immutable"
MUTABLE_PUBLIC_CACHE = "public, s-maxage=3600, max-age=60"
PRIVATE_CACHE = "private, no-store, no-cache, must-revalidate"


def get_cache_control(is_private: bool, is_immutable: bool) -> str:
    if is_private:
        return PRIVATE_CACHE
    if is_immutable:
        return IMMUTABLE_CACHE
    return MUTABLE_PUBLIC_CACHE


def check_etag_match(if_none_match: str | None, etag: str) -> bool:
    if if_none_match is None:
        return False
    tags = [t.strip().strip('"') for t in if_none_match.split(",")]
    return etag.strip('"') in tags or if_none_match.strip() == "*"
