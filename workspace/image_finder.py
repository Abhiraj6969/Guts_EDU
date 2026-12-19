"""Find attributed educational diagrams, flowcharts, and images from Wikimedia Commons & Openverse."""
from base64 import b64encode

import httpx


class EducationalImageFinder:
    def _download_data_uri(self, url: str) -> str:
        try:
            with httpx.stream("GET", url, timeout=5, follow_redirects=True, headers={"User-Agent": "GUTS-EDU/2.0"}) as image:
                image.raise_for_status()
                mime = image.headers.get("Content-Type", "").split(";")[0].lower()
                if mime not in {"image/jpeg", "image/png", "image/webp", "image/gif", "image/svg+xml"}:
                    return ""
                data = bytearray()
                for chunk in image.iter_bytes(16384):
                    data.extend(chunk)
                    if len(data) > 350000:
                        return ""
            if not data:
                return ""
            return f"data:{mime};base64,{b64encode(data).decode('ascii')}"
        except httpx.HTTPError:
            return ""

    def _search_wikimedia(self, query: str, max_results: int) -> list[dict[str, str]]:
        images: list[dict[str, str]] = []
        try:
            resp = httpx.get(
                "https://commons.wikimedia.org/w/api.php",
                params={
                    "action": "query",
                    "generator": "search",
                    "gsrsearch": f"{query} diagram OR flowchart",
                    "gsrnamespace": "6",
                    "gsrlimit": max(3, max_results * 2),
                    "prop": "imageinfo",
                    "iiprop": "url|mime",
                    "iiurlwidth": "800",
                    "format": "json",
                },
                headers={"User-Agent": "GUTS-EDU/2.0"},
                timeout=6,
            )
            resp.raise_for_status()
            pages = (resp.json().get("query") or {}).get("pages") or {}
            for page in pages.values():
                info = (page.get("imageinfo") or [{}])[0]
                thumb = info.get("thumburl") or info.get("url") or ""
                if not thumb:
                    continue
                embedded = self._download_data_uri(thumb)
                if embedded:
                    images.append({
                        "title": page.get("title", query).replace("File:", ""),
                        "url": embedded,
                        "source": info.get("descriptionurl") or "",
                        "credit": "Wikimedia Commons",
                    })
                if len(images) >= max_results:
                    break
        except (httpx.HTTPError, ValueError, KeyError):
            pass
        return images

    def _search_wikipedia(self, query: str) -> list[dict[str, str]]:
        try:
            resp = httpx.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "generator": "search",
                    "gsrsearch": query,
                    "gsrlimit": "3",
                    "prop": "pageimages",
                    "pithumbsize": "800",
                    "format": "json",
                },
                headers={"User-Agent": "GUTS-EDU/2.0"},
                timeout=4,
            )
            resp.raise_for_status()
            pages = (resp.json().get("query") or {}).get("pages") or {}
            for page in pages.values():
                thumb = (page.get("thumbnail") or {}).get("source") or ""
                if thumb:
                    embedded = self._download_data_uri(thumb)
                    if embedded:
                        return [{
                            "title": page.get("title", query),
                            "url": embedded,
                            "source": "",
                            "credit": "Wikipedia",
                        }]
        except (httpx.HTTPError, ValueError, KeyError):
            pass
        return []

    def search_images(self, query: str, max_results: int = 3) -> list[dict[str, str]]:
        q = query.strip()[:100]
        if not q:
            return []
        images = self._search_wikimedia(q, max_results)
        if not images:
            images = self._search_wikipedia(q)
        if len(images) >= max_results:
            return images[:max_results]
        try:
            response = httpx.get(
                "https://api.openverse.org/v1/images/",
                params={"q": q, "page_size": max_results, "mature": "false"},
                timeout=6,
            )
            response.raise_for_status()
            for item in response.json().get("results", []):
                thumbnail = item.get("thumbnail") or ""
                if thumbnail.startswith("https://api.openverse.org/") and not item.get("mature"):
                    embedded = self._download_data_uri(thumbnail)
                    if embedded:
                        images.append({
                            "title": item.get("title") or q,
                            "url": embedded,
                            "source": item.get("foreign_landing_url") or "",
                            "credit": " | ".join(filter(None, [
                                item.get("creator"),
                                (item.get("license") or "").upper(),
                                item.get("license_version"),
                            ])),
                        })
                if len(images) >= max_results:
                    break
        except (httpx.HTTPError, ValueError, KeyError):
            pass
        return images[:max_results]
