import hashlib


def compute_etag(data: bytes) -> str:
    sha256_hash = hashlib.sha256(data).hexdigest()
    return f'"{sha256_hash}"'
