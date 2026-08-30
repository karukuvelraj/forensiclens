"""
URL Image Fetcher
Downloads images from direct URLs and social media links.
Supports: Direct image URLs, Instagram, Twitter/X, Facebook, Reddit, Wikipedia, and generic image URLs.
"""

import re
import uuid
import urllib.request
import urllib.parse
import urllib.error
from pathlib import Path

# Supported direct image extensions
IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tiff', '.gif'}

# Browser-like headers to avoid 403 blocks
HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/124.0.0.0 Safari/537.36'
    ),
    'Accept': 'image/avif,image/webp,image/apng,image/*,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
    'Referer': 'https://www.google.com/',
}

# Social media URL pattern detectors
SOCIAL_PATTERNS = {
    'instagram': r'(instagram\.com)',
    'twitter':   r'(twitter\.com|x\.com)',
    'facebook':  r'(facebook\.com|fb\.com)',
    'reddit':    r'(reddit\.com|redd\.it|i\.redd\.it|preview\.redd\.it)',
    'wikipedia': r'(wikipedia\.org|wikimedia\.org)',
    'imgur':     r'(imgur\.com)',
    'pbs_twimg': r'(pbs\.twimg\.com)',
}


def detect_platform(url: str) -> str:
    """Detect which social media platform the URL is from."""
    for platform, pattern in SOCIAL_PATTERNS.items():
        if re.search(pattern, url, re.IGNORECASE):
            return platform
    return 'direct'


def is_direct_image_url(url: str) -> bool:
    """Check if URL points directly to an image file."""
    path = urllib.parse.urlparse(url).path.lower()
    return any(path.endswith(ext) for ext in IMAGE_EXTENSIONS)


def try_extract_image_url(url: str, platform: str) -> str:
    """
    Try to extract a direct image URL from a social media page URL.
    For platforms that don't allow scraping, return the original URL
    and let the download attempt handle it.
    """
    parsed = urllib.parse.urlparse(url)

    # Twitter/X: pbs.twimg.com image links are direct
    if 'pbs.twimg.com' in url:
        # Ensure we get the best quality: append ?format=jpg&name=large
        if '?' not in url:
            return url + '?format=jpg&name=large'
        return url

    # Reddit: i.redd.it and preview.redd.it are direct image hosts
    if 'i.redd.it' in url or 'preview.redd.it' in url:
        return url

    # Imgur: convert page URL to direct image
    if 'imgur.com' in url and not is_direct_image_url(url):
        # e.g. https://imgur.com/abc123 → https://i.imgur.com/abc123.jpg
        img_id = parsed.path.strip('/').split('/')[-1]
        if img_id and '.' not in img_id:
            return f'https://i.imgur.com/{img_id}.jpg'

    # Wikipedia/Wikimedia: links to file pages — extract direct image
    if 'wikipedia.org' in url and '/wiki/File:' in url:
        # Can't easily extract without scraping; return as-is
        pass

    return url


def download_image(url: str, save_dir: str) -> dict:
    """
    Download an image from a URL (direct or social media) and save to disk.

    Returns:
        dict with keys:
          - success (bool)
          - file_path (str): local path if successful
          - image_url (str): local serve path
          - platform (str): detected platform
          - original_url (str)
          - error (str): error message if failed
          - warning (str): non-fatal warning (e.g. platform limitations)
    """
    url = url.strip()
    if not url:
        return {'success': False, 'error': 'No URL provided.'}

    # Basic URL validation
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ('http', 'https'):
        return {'success': False, 'error': 'URL must start with http:// or https://'}

    platform = detect_platform(url)
    warning = None

    # Platform-specific warnings
    platform_warnings = {
        'instagram': (
            'Instagram requires login to access most images. '
            'Please use a direct image URL (right-click image → Copy image address) instead.'
        ),
        'facebook': (
            'Facebook blocks automated image downloads. '
            'Please use a direct image URL (right-click image → Copy image address) instead.'
        ),
        'twitter': (
            'For Twitter/X, use the direct image URL from pbs.twimg.com '
            '(right-click image → Copy image address) for best results.'
        ),
    }
    if platform in platform_warnings:
        warning = platform_warnings[platform]

    # Try to get a direct image URL
    direct_url = try_extract_image_url(url, platform)

    # Determine file extension
    path_part = urllib.parse.urlparse(direct_url).path.lower()
    suffix = None
    for ext in IMAGE_EXTENSIONS:
        if path_part.endswith(ext):
            suffix = ext
            break
    if not suffix:
        suffix = '.jpg'  # default assumption

    # Save path
    file_id = str(uuid.uuid4())
    save_path = Path(save_dir) / f'{file_id}{suffix}'

    # Attempt download
    try:
        req = urllib.request.Request(direct_url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=15) as response:
            # Check content type
            content_type = response.headers.get('Content-Type', '')
            if 'image' not in content_type and 'octet-stream' not in content_type:
                return {
                    'success': False,
                    'error': (
                        f'The URL did not return an image (got: {content_type}). '
                        'Please use a direct image URL — right-click the image and choose '
                        '"Copy image address" or "Copy image link".'
                    ),
                    'platform': platform,
                    'original_url': url,
                }

            # Enforce max size: 10 MB
            data = response.read(10 * 1024 * 1024 + 1)
            if len(data) > 10 * 1024 * 1024:
                return {'success': False, 'error': 'Image too large (max 10 MB).', 'platform': platform, 'original_url': url}

            # Detect extension from content type if not already known
            if 'png' in content_type:
                suffix = '.png'
            elif 'webp' in content_type:
                suffix = '.webp'
            elif 'jpeg' in content_type or 'jpg' in content_type:
                suffix = '.jpg'

            # Re-build save path with correct extension
            save_path = Path(save_dir) / f'{file_id}{suffix}'
            save_path.write_bytes(data)

        return {
            'success': True,
            'file_path': str(save_path),
            'image_url': f'/uploads/{file_id}{suffix}',
            'platform': platform,
            'original_url': url,
            'warning': warning,
        }

    except urllib.error.HTTPError as e:
        if e.code == 403:
            msg = (
                f'Access denied (HTTP 403) — {platform.title() if platform != "direct" else "This site"} '
                'blocked the download. Please right-click the image and use "Copy image address" to get a direct link.'
            )
        elif e.code == 404:
            msg = 'Image not found (HTTP 404). The URL may be expired or incorrect.'
        else:
            msg = f'HTTP error {e.code}: {e.reason}.'
        return {'success': False, 'error': msg, 'platform': platform, 'original_url': url}

    except urllib.error.URLError as e:
        return {'success': False, 'error': f'Could not connect: {e.reason}', 'platform': platform, 'original_url': url}

    except Exception as e:
        return {'success': False, 'error': f'Download failed: {str(e)}', 'platform': platform, 'original_url': url}
