import os
import re
import ipaddress
import socket
import shutil
import subprocess
from urllib.parse import urlparse, urljoin
from datetime import datetime, timezone
import requests
from flask import Flask, render_template, request, jsonify, Response, send_from_directory
from flask_cors import CORS

app = Flask(__name__, static_folder="static", template_folder="templates")
CORS(app)

SITE_NAME = os.environ.get("SITE_NAME", "SaveVideoFast").strip()
ENV_SITE_URL = os.environ.get("SITE_URL", "").strip().rstrip("/")
IG_HANDLE = os.environ.get("IG_HANDLE", "sumitsingh_2157").strip().lstrip("@")
GA_ID = os.environ.get("GA_MEASUREMENT_ID", "").strip()

# Primary All-in-One RapidAPI (YouTube, TikTok, Facebook, X, Pinterest, Snapchat, Threads, Reddit, LinkedIn, Instagram)
RAPIDAPI_HOST = os.environ.get(
    "RAPIDAPI_HOST",
    "social-download-all-in-one.p.rapidapi.com"
).strip()

RAPIDAPI_ENDPOINT = os.environ.get(
    "RAPIDAPI_ENDPOINT",
    f"https://{RAPIDAPI_HOST}/v1/social/autolink"
).strip()

RAPIDAPI_METHOD = os.environ.get("RAPIDAPI_METHOD", "POST").strip().upper()

# Dedicated Instagram Story / Profile / Reels Backup RapidAPI
IG_RAPIDAPI_HOST = os.environ.get(
    "IG_RAPIDAPI_HOST",
    "instagram-downloader-download-instagram-stories-videos4.p.rapidapi.com"
).strip()

IG_RAPIDAPI_ENDPOINT = os.environ.get(
    "IG_RAPIDAPI_ENDPOINT",
    f"https://{IG_RAPIDAPI_HOST}/convert"
).strip()

# Optional Dedicated Platform Profile/Post Backup APIs
SNAP_RAPIDAPI_HOST = os.environ.get("SNAP_RAPIDAPI_HOST", "").strip()
SNAP_RAPIDAPI_ENDPOINT = os.environ.get("SNAP_RAPIDAPI_ENDPOINT", "").strip()
TIKTOK_RAPIDAPI_HOST = os.environ.get("TIKTOK_RAPIDAPI_HOST", "").strip()
TIKTOK_RAPIDAPI_ENDPOINT = os.environ.get("TIKTOK_RAPIDAPI_ENDPOINT", "").strip()
YT_RAPIDAPI_HOST = os.environ.get("YT_RAPIDAPI_HOST", "").strip()
YT_RAPIDAPI_ENDPOINT = os.environ.get("YT_RAPIDAPI_ENDPOINT", "").strip()

MAX_MEDIA_ITEMS = 60

def get_site_url():
    """Auto-detects live domain (Render or Custom Domain) if SITE_URL is not manually set."""
    if ENV_SITE_URL:
        return ENV_SITE_URL
    try:
        proto = request.headers.get("X-Forwarded-Proto", request.scheme or "https").split(",")[0].strip()
        host = request.headers.get("X-Forwarded-Host", request.host).split(",")[0].strip()
        if host:
            return f"{proto}://{host}".rstrip("/")
    except Exception:
        pass
    return "https://savevideofast.onrender.com"

def is_safe_public_url(target_url):
    """Validates that URL uses http/https and resolves only to public (non-private/loopback) IPs."""
    try:
        parsed = urlparse(target_url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return False
        host = parsed.hostname.strip().lower()
        if host in ("localhost", "localhost.localdomain") or host.endswith(".local"):
            return False
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
        if not infos:
            return False
        for info in infos:
            ip_str = info[4][0]
            ip_obj = ipaddress.ip_address(ip_str)
            if (
                ip_obj.is_private
                or ip_obj.is_loopback
                or ip_obj.is_link_local
                or ip_obj.is_multicast
                or ip_obj.is_reserved
                or ip_obj.is_unspecified
            ):
                return False
        return True
    except Exception:
        return False

SEO_PAGES = {
    "/": {
        "platform": "instagram",
        "mode": "Reels",
        "title": f"{SITE_NAME} (2027) — Free All-in-One Video, Reels, Story, Snapchat, YouTube & TikTok HD Downloader",
        "description": f"{SITE_NAME} is the fastest free All-in-One Social Media Downloader. Download Instagram Reels & @Username Stories, Snapchat Stories & Spotlight, YouTube 4K/Shorts, TikTok No Watermark, Facebook, X, Pinterest, Threads, Reddit & LinkedIn.",
        "keywords": f"{SITE_NAME}, SaveVideoFast Downloader, All in One Video Downloader 2027, Instagram Story Viewer, Snapchat Story Downloader, YouTube Shorts Downloader, TikTok No Watermark, Threads Video Downloader, Reddit Video Downloader",
        "h1_top": "All-in-One ",
        "h1_grad": "Social Media",
        "h1_bottom": "Fast HD Downloader",
        "subtitle": "Download Instagram, Snapchat, YouTube 4K/Shorts, TikTok No Watermark, Facebook, X, Pinterest, Threads, Reddit & LinkedIn in original HD.",
        "priority": "1.0"
    },
    "/instagram-downloader": {
        "platform": "instagram",
        "mode": "Reels",
        "title": f"Instagram All-in-One Downloader HD (2027) — Reels, Story, DP & MP3 | {SITE_NAME}",
        "description": "Download Instagram Reels, Stories anonymously by @username, HD Profile DP, Audio MP3, Videos, Photos & Highlights in Full HD.",
        "keywords": "Instagram Downloader, IG Reels Downloader, Instagram Story Saver, Instagram HD DP",
        "h1_top": "Instagram ",
        "h1_grad": "All-in-One",
        "h1_bottom": "HD Downloader",
        "subtitle": "Download Instagram Reels, Stories by @username, HD DP, Audio MP3, Videos, Photos, Carousels & Highlights without login.",
        "priority": "0.95"
    },
    "/reels-downloader": {
        "platform": "instagram",
        "mode": "Reels",
        "title": f"Instagram Reels Downloader 1080p HD (2027) — No Watermark | {SITE_NAME}",
        "description": "Save public Instagram Reels in Full HD 1080p MP4 with original audio and zero watermark on Android, iPhone, PC & Laptop.",
        "keywords": "Instagram Reels Downloader, Download IG Reels HD, Reels MP4 Downloader",
        "h1_top": "Instagram ",
        "h1_grad": "Reels Downloader",
        "h1_bottom": "Full HD 1080p",
        "subtitle": "Paste any public Instagram Reel link to download crisp 1080p MP4 video with sound and no watermark.",
        "priority": "0.95"
    },
    "/story-saver": {
        "platform": "instagram",
        "mode": "Story",
        "title": f"Instagram Story Viewer & Saver (2027) — Download by @Username | {SITE_NAME}",
        "description": "View and download public Instagram Stories anonymously in HD. Just type @username or paste Story link — auto-scrolls straight to download.",
        "keywords": "Instagram Story Viewer, Instagram Story Saver, Download IG Story by Username, Anonymous Story Viewer",
        "h1_top": "Instagram ",
        "h1_grad": "Story Viewer",
        "h1_bottom": "Anonymous & HD Saver",
        "subtitle": "Type any public @username or paste a Story link to view and save Stories anonymously without login.",
        "priority": "0.95"
    },
    "/hd-dp-downloader": {
        "platform": "instagram",
        "mode": "DP",
        "title": f"Instagram HD DP Downloader (2027) — Full-Size Profile Photo | {SITE_NAME}",
        "description": "View and save any public Instagram Profile Picture (DP) in original Full HD size by entering @username.",
        "keywords": "Instagram HD DP Downloader, IG Profile Picture Zoom, Insta DP Saver",
        "h1_top": "Instagram ",
        "h1_grad": "HD DP Saver",
        "h1_bottom": "Full-Size Profile Photo",
        "subtitle": "Enter any public @username or profile link to zoom and download the Profile Picture in original HD.",
        "priority": "0.90"
    },
    "/snapchat-downloader": {
        "platform": "snapchat",
        "mode": "Snap Story",
        "title": f"Snapchat Story & Spotlight Downloader HD (2027) — By @Username or Link | {SITE_NAME}",
        "description": "View and download public Snapchat Stories by @username and save Snapchat Spotlight videos in Full HD MP4 without watermark.",
        "keywords": "Snapchat Story Downloader, Snapchat Spotlight Downloader, Download Snap Story by Username",
        "h1_top": "Snapchat ",
        "h1_grad": "Story & Spotlight",
        "h1_bottom": "Fast HD Downloader",
        "subtitle": "Enter any public Snapchat @username or paste a Spotlight / Story link to download in original HD.",
        "priority": "0.95"
    },
    "/youtube-downloader": {
        "platform": "youtube",
        "mode": "YT Video",
        "title": f"YouTube Video & Shorts Downloader 4K / MP3 (2027) | {SITE_NAME}",
        "description": "Download YouTube Videos up to 4K/1080p, YouTube Shorts, and MP3 Audio fast and free on Mobile, PC & Laptop.",
        "keywords": "YouTube Downloader 4K, YouTube Shorts Downloader, YouTube to MP3, Free YT Video Saver",
        "h1_top": "YouTube ",
        "h1_grad": "4K & Shorts",
        "h1_bottom": "Fast HD Downloader",
        "subtitle": "Paste any YouTube Video or Shorts link to download in 4K, 1080p HD MP4, or high-quality MP3 audio.",
        "priority": "0.95"
    },
    "/tiktok-downloader": {
        "platform": "tiktok",
        "mode": "No Watermark",
        "title": f"TikTok Video & Story Downloader Without Watermark HD (2027) | {SITE_NAME}",
        "description": "Download TikTok videos without watermark, TikTok Stories, Slideshows, and MP3 audio for free on Android, iOS & Desktop.",
        "keywords": "TikTok Downloader No Watermark, TikTok Story Downloader, Save TikTok HD, TikTok MP3 Downloader",
        "h1_top": "TikTok ",
        "h1_grad": "No Watermark",
        "h1_bottom": "HD Video, Story & MP3",
        "subtitle": "Save clean TikTok videos without watermark, Stories, Slideshows, or extract MP3 audio instantly.",
        "priority": "0.95"
    },
    "/facebook-downloader": {
        "platform": "facebook",
        "mode": "FB Video",
        "title": f"Facebook Video & Reels Downloader HD (2027) | {SITE_NAME}",
        "description": "Download public Facebook Videos, FB Reels, and Stories in Full HD 1080p MP4 directly to your gallery or PC.",
        "keywords": "Facebook Video Downloader, FB Reels Downloader HD, Save Facebook Video",
        "h1_top": "Facebook ",
        "h1_grad": "Video & Reels",
        "h1_bottom": "Full HD Downloader",
        "subtitle": "Paste any public Facebook Video or Reels link to save in original HD MP4 quality without login.",
        "priority": "0.90"
    },
    "/twitter-downloader": {
        "platform": "twitter",
        "mode": "X Video",
        "title": f"X (Twitter) Video & GIF Downloader HD (2027) | {SITE_NAME}",
        "description": "Download X (Twitter) videos, GIFs, and HD photos in one click on Mobile, Laptop & Desktop.",
        "keywords": "X Video Downloader, Twitter Video Downloader HD, Save Twitter GIF",
        "h1_top": "X (Twitter) ",
        "h1_grad": "Video & GIF",
        "h1_bottom": "Fast HD Downloader",
        "subtitle": "Paste any public X / Twitter post link to download HD videos, GIFs, and full-resolution images.",
        "priority": "0.90"
    },
    "/pinterest-downloader": {
        "platform": "pinterest",
        "mode": "Pin Video",
        "title": f"Pinterest Video & HD Image Downloader (2027) | {SITE_NAME}",
        "description": "Save Pinterest videos, Idea Pins, and original HD images directly to your phone or computer.",
        "keywords": "Pinterest Video Downloader, Save Pinterest Image HD, Idea Pin Downloader",
        "h1_top": "Pinterest ",
        "h1_grad": "Video & Photo",
        "h1_bottom": "HD Pin Downloader",
        "subtitle": "Paste any Pinterest Pin link to save HD MP4 videos and high-resolution JPG images instantly.",
        "priority": "0.85"
    },
    "/threads-downloader": {
        "platform": "threads",
        "mode": "Threads Video",
        "title": f"Threads Video & Photo Downloader HD (2027) | {SITE_NAME}",
        "description": "Download public Meta Threads videos, HD photos, and voice notes directly to your device for free.",
        "keywords": "Threads Video Downloader, Save Threads Photo HD, Meta Threads Downloader",
        "h1_top": "Threads ",
        "h1_grad": "Video & Photo",
        "h1_bottom": "Fast HD Downloader",
        "subtitle": "Paste any public Threads post link to save HD videos, photos, and audio in one tap.",
        "priority": "0.90"
    },
    "/reddit-downloader": {
        "platform": "reddit",
        "mode": "Reddit Video",
        "title": f"Reddit Video Downloader With Audio HD (2027) | {SITE_NAME}",
        "description": "Download Reddit videos with sound in HD MP4, GIFs, and high-res images free on Mobile & PC.",
        "keywords": "Reddit Video Downloader with Audio, Save Reddit Video HD, Reddit GIF Saver",
        "h1_top": "Reddit ",
        "h1_grad": "Video + Audio",
        "h1_bottom": "HD MP4 Downloader",
        "subtitle": "Paste any Reddit post link to download HD videos with sound, GIFs, and photos.",
        "priority": "0.90"
    },
    "/linkedin-downloader": {
        "platform": "linkedin",
        "mode": "LinkedIn Video",
        "title": f"LinkedIn Video & Post Media Downloader HD (2027) | {SITE_NAME}",
        "description": "Download public LinkedIn videos and HD images directly to your phone or computer without login.",
        "keywords": "LinkedIn Video Downloader, Save LinkedIn Video HD, LinkedIn Post Downloader",
        "h1_top": "LinkedIn ",
        "h1_grad": "Video & Media",
        "h1_bottom": "Fast HD Downloader",
        "subtitle": "Paste any public LinkedIn post link to save HD videos and images cleanly.",
        "priority": "0.85"
    },
    "/audio-mp3": {
        "platform": "instagram",
        "mode": "Audio",
        "title": f"Social Media Audio MP3 Downloader (2027) — Reels, YT & TikTok MP3 | {SITE_NAME}",
        "description": "Extract and download high-quality MP3 audio from Instagram Reels, YouTube, TikTok, and Facebook videos for free.",
        "keywords": "Reels Audio MP3 Downloader, Video to MP3 Online, TikTok Audio Saver",
        "h1_top": "All-in-One ",
        "h1_grad": "Audio MP3",
        "h1_bottom": "Music & Sound Extractor",
        "subtitle": "Paste any Reels, YouTube, TikTok, or Facebook link to extract and download clean MP3 audio.",
        "priority": "0.90"
    }
}

LEGAL_PAGES = {
    "/privacy-policy": {
        "title": f"Privacy Policy — {SITE_NAME}",
        "heading": "Privacy Policy",
        "updated": "December 2026",
        "body": f"""
        <p>At <strong>{SITE_NAME}</strong>, your privacy is our top priority. This Privacy Policy explains how we handle data when you use our free All-in-One Downloader.</p>
        <h3>1. Zero Login &amp; No Media Storage</h3>
        <p>We never ask for your Instagram, Snapchat, YouTube, TikTok, or Facebook password. We do not store, archive, or log your downloaded videos, photos, or usernames on our servers.</p>
        <h3>2. Browser LocalStorage</h3>
        <p>Your "Recent Searches" history is stored strictly inside your own device browser (LocalStorage) so you can re-open links quickly, and you can clear it anytime in one tap.</p>
        <h3>3. Contact</h3>
        <p>Questions about privacy? Email us at <strong>amitsingh87417@gmail.com</strong> or follow us on Instagram <a href="https://www.instagram.com/{IG_HANDLE}/" target="_blank" rel="noopener" style="color:#ec4899;">@{IG_HANDLE}</a>.</p>
        """
    },
    "/terms": {
        "title": f"Terms of Service — {SITE_NAME}",
        "heading": "Terms of Service",
        "updated": "December 2026",
        "body": f"""
        <p>By using <strong>{SITE_NAME}</strong>, you agree to the following Terms of Service:</p>
        <h3>1. Personal &amp; Fair Use</h3>
        <p>{SITE_NAME} is an online utility designed for saving publicly accessible social media files for personal, offline, non-commercial viewing.</p>
        <h3>2. Copyright Responsibility</h3>
        <p>You are responsible for respecting the intellectual property rights of creators and obtaining permission before redistributing any downloaded media.</p>
        <h3>3. Public Content Only</h3>
        <p>Our service works exclusively with publicly available links and public profiles. We do not bypass private account locks or DRM protections.</p>
        <h3>4. Independent Tool</h3>
        <p>{SITE_NAME} is an independent web application and is not affiliated with Meta (Instagram/Facebook/Threads), Snap Inc., Google (YouTube), ByteDance (TikTok), X Corp, Reddit, LinkedIn, or Pinterest.</p>
        """
    },
    "/disclaimer": {
        "title": f"DMCA & Disclaimer — {SITE_NAME}",
        "heading": "DMCA &amp; Disclaimer",
        "updated": "December 2026",
        "body": f"""
        <p><strong>{SITE_NAME}</strong> respects copyright law and complies with the Digital Millennium Copyright Act (DMCA).</p>
        <h3>1. No Hosted Media Files</h3>
        <p>{SITE_NAME} does not host or store any copyrighted media files on its servers. All media streams are retrieved directly from public third-party CDN servers at the user's request.</p>
        <h3>2. DMCA Contact</h3>
        <p>If you are a rights holder and have a concern, please contact <strong>amitsingh87417@gmail.com</strong> and we will respond promptly.</p>
        """
    }
}

BLOG_POSTS = {
    "how-to-download-instagram-stories-by-username": {
        "title": f"How to View & Save Instagram & Snapchat Stories by @Username (2027) — {SITE_NAME}",
        "heading": "How to View & Save Instagram & Snapchat Stories by @Username",
        "date": "December 2026",
        "read_time": "3 min read",
        "tag": "Story Guide",
        "summary": "Enter any public @username on Instagram or Snapchat to view and save HD Stories anonymously with auto-scroll.",
        "body": f"""
        <p>Want to check or save a public Instagram or Snapchat Story without appearing in the viewer list? With <strong>{SITE_NAME}</strong>, you don't even need to copy a Story link.</p>
        <h3>Step 1: Pick Instagram or Snapchat &rarr; Story Viewer</h3>
        <p>Tap the <strong>Instagram</strong> or <strong>Snapchat</strong> platform button, then tap <strong>Story Viewer</strong> right below it.</p>
        <h3>Step 2: Type the @Username</h3>
        <p>Enter any public <strong>@username</strong> and press <strong>Download HD</strong>.</p>
        <h3>Step 3: Auto-Scroll &amp; Save</h3>
        <p>The page automatically scrolls straight down to the Story cards so you can preview and save any photo or video in original HD quality.</p>
        """
    },
    "download-tiktok-and-reels-without-watermark": {
        "title": f"Download TikTok, Reels & Snapchat Spotlight Without Watermark (2027) — {SITE_NAME}",
        "heading": "Download TikTok, Reels & Snapchat Spotlight Without Watermark",
        "date": "December 2026",
        "read_time": "2 min read",
        "tag": "HD Video Guide",
        "summary": "Save clean, watermark-free MP4 videos from TikTok, Instagram Reels, Snapchat Spotlight, and YouTube Shorts on any phone or PC.",
        "body": f"""
        <p>Built-in app download buttons often stamp logos across your video or compress the resolution. Here is how to keep original crisp quality:</p>
        <h3>1. Copy Any Public Video Link</h3>
        <p>Tap <strong>Share &rarr; Copy Link</strong> on Instagram Reels, TikTok, Snapchat Spotlight, YouTube Shorts, or Facebook Reels.</p>
        <h3>2. Paste &amp; Auto-Detect</h3>
        <p>Paste the link into <strong>{SITE_NAME}</strong>. Our smart detector automatically switches to the right platform for you.</p>
        <h3>3. One-Tap Direct Download</h3>
        <p>Tap <strong>Download HD</strong> to save the clean MP4 video directly to your phone gallery or laptop Downloads folder.</p>
        """
    },
    "all-in-one-youtube-4k-and-mp3-guide": {
        "title": f"How to Save YouTube 4K, Reddit Audio & Threads Videos on Mobile & PC (2027) — {SITE_NAME}",
        "heading": "How to Save YouTube 4K, Reddit Audio & Threads Videos on Mobile & PC",
        "date": "December 2026",
        "read_time": "3 min read",
        "tag": "Multi-Platform Guide",
        "summary": "Download YouTube 4K/MP3, Reddit videos with sound, Threads HD posts, and LinkedIn videos in one place.",
        "body": f"""
        <p>Whether you're saving a YouTube tutorial, a Reddit clip with sound, or a Threads video, <strong>{SITE_NAME}</strong> handles all 10 top platforms in one clean interface.</p>
        <h3>1. Select Your Platform</h3>
        <p>Tap <strong>YouTube</strong>, <strong>Reddit</strong>, <strong>Threads</strong>, or <strong>LinkedIn</strong> on the homepage.</p>
        <h3>2. Paste &amp; Choose Quality</h3>
        <p>Paste your link and hit <strong>Download HD</strong>. Available resolutions and MP3 audio streams appear immediately below.</p>
        """
    }
}

def get_api_keys(prefix="RAPIDAPI_KEY"):
    keys = []
    main_key = os.environ.get(prefix, "").strip()
    if main_key:
        for k in main_key.split(","):
            if k.strip() and k.strip() not in keys:
                keys.append(k.strip())
    for i in range(2, 16):
        extra = os.environ.get(f"{prefix}_{i}", "").strip()
        if extra and extra not in keys:
            keys.append(extra)
    return keys

def render_seo_page(path):
    meta = SEO_PAGES.get(path, SEO_PAGES["/"])
    base = get_site_url()
    canonical = f"{base}{path}" if path != "/" else f"{base}/"
    return render_template(
        "index.html",
        site_name=SITE_NAME,
        site_url=base,
        ig_handle=IG_HANDLE,
        page=meta,
        canonical_url=canonical,
        current_path=path,
        ga_id=GA_ID,
        blogs=BLOG_POSTS
    )

for _route_path in SEO_PAGES.keys():
    def _make_view(p):
        def _view():
            return render_seo_page(p)
        _view.__name__ = "view_" + (p.strip("/").replace("-", "_") or "home")
        return _view
    app.add_url_rule(_route_path, view_func=_make_view(_route_path))

@app.route("/privacy-policy")
def page_privacy():
    base = get_site_url()
    return render_template("legal.html", site_name=SITE_NAME, site_url=base, ig_handle=IG_HANDLE, legal=LEGAL_PAGES["/privacy-policy"], canonical_url=f"{base}/privacy-policy", ga_id=GA_ID)

@app.route("/terms")
def page_terms():
    base = get_site_url()
    return render_template("legal.html", site_name=SITE_NAME, site_url=base, ig_handle=IG_HANDLE, legal=LEGAL_PAGES["/terms"], canonical_url=f"{base}/terms", ga_id=GA_ID)

@app.route("/disclaimer")
def page_disclaimer():
    base = get_site_url()
    return render_template("legal.html", site_name=SITE_NAME, site_url=base, ig_handle=IG_HANDLE, legal=LEGAL_PAGES["/disclaimer"], canonical_url=f"{base}/disclaimer", ga_id=GA_ID)

@app.route("/about")
def page_about():
    base = get_site_url()
    about_data = {
        "title": f"About Us — {SITE_NAME}",
        "heading": f"About {SITE_NAME}",
        "updated": "December 2026",
        "body": f"""
        <p><strong>{SITE_NAME}</strong> is a modern, fast, and login-free All-in-One Social Media Downloader built to work seamlessly on Mobile phones, Tablets, Laptops, and Desktop PCs.</p>
        <h3>Top 10+ Supported Platforms</h3>
        <p>Download Instagram (Reels, @Username Stories, HD DP, MP3), Snapchat (Stories &amp; Spotlight), YouTube (4K/Shorts/MP3), TikTok (No Watermark, Stories, MP3), Facebook (Videos &amp; Reels), X (Twitter), Pinterest, Threads, Reddit (with Audio), and LinkedIn — all in one clean interface.</p>
        <h3>Follow Our Official Instagram</h3>
        <p>Stay updated with new features and tips by following <a href="https://www.instagram.com/{IG_HANDLE}/" target="_blank" rel="noopener" style="color:#ec4899; font-weight:700;">@{IG_HANDLE}</a> on Instagram.</p>
        <h3>Our Other Free Platforms</h3>
        <p>Explore our other free web tools including <a href="https://sarkari-jobs-fast.onrender.com/" target="_blank" rel="noopener" style="color:#ec4899;">Sarkari Jobs Fast</a> and <a href="https://growglobalsocial.vercel.app/" target="_blank" rel="noopener" style="color:#ec4899;">Grow Global Social</a>.</p>
        """
    }
    return render_template("legal.html", site_name=SITE_NAME, site_url=base, ig_handle=IG_HANDLE, legal=about_data, canonical_url=f"{base}/about", ga_id=GA_ID)

@app.route("/blog/<slug>")
def page_blog_post(slug):
    post = BLOG_POSTS.get(slug)
    if not post:
        return render_seo_page("/")
    base = get_site_url()
    legal_like = {
        "title": post["title"],
        "heading": post["heading"],
        "updated": f'{post["date"]} • {post["read_time"]}',
        "body": post["body"]
    }
    return render_template("legal.html", site_name=SITE_NAME, site_url=base, ig_handle=IG_HANDLE, legal=legal_like, canonical_url=f"{base}/blog/{slug}", ga_id=GA_ID)

@app.route("/contact")
def page_contact():
    base = get_site_url()
    return render_template("contact.html", site_name=SITE_NAME, site_url=base, ig_handle=IG_HANDLE, canonical_url=f"{base}/contact", ga_id=GA_ID)

@app.route("/sw.js")
def service_worker():
    return send_from_directory(app.static_folder, "sw.js", mimetype="application/javascript")

@app.route("/ping")
@app.route("/health")
def health_check():
    return jsonify({
        "status": "ok",
        "service": SITE_NAME,
        "site_url": get_site_url(),
        "instagram": f"@{IG_HANDLE}",
        "keys_loaded": len(get_api_keys("RAPIDAPI_KEY")),
        "ig_keys_loaded": len(get_api_keys("IG_RAPIDAPI_KEY")),
        "rapidapi_host": RAPIDAPI_HOST,
        "max_media_items": MAX_MEDIA_ITEMS,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), 200

@app.route("/favicon.ico")
def favicon_ico():
    return send_from_directory(app.static_folder, "favicon.ico", mimetype="image/vnd.microsoft.icon")

@app.route("/favicon.svg")
def favicon_svg():
    return send_from_directory(app.static_folder, "favicon.svg", mimetype="image/svg+xml")

@app.route("/favicon.png")
def favicon_png():
    return send_from_directory(app.static_folder, "favicon.png", mimetype="image/png")

@app.route("/apple-touch-icon.png")
def apple_touch_icon():
    return send_from_directory(app.static_folder, "apple-touch-icon.png", mimetype="image/png")

@app.route("/site.webmanifest")
def webmanifest():
    return send_from_directory(app.static_folder, "site.webmanifest", mimetype="application/manifest+json")

@app.route("/robots.txt")
def robots():
    base = get_site_url()
    txt = f"""User-agent: *
Allow: /
Disallow: /api/

Sitemap: {base}/sitemap.xml
"""
    return Response(txt, mimetype="text/plain")

@app.route("/sitemap.xml")
def sitemap():
    base = get_site_url()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    urls_xml = []
    for path, meta in SEO_PAGES.items():
        loc = f"{base}{path}" if path != "/" else f"{base}/"
        urls_xml.append(f"""  <url>
    <loc>{loc}</loc>
    <lastmod>{today}</lastmod>
    <changefreq>daily</changefreq>
    <priority>{meta["priority"]}</priority>
  </url>""")
    for slug in BLOG_POSTS.keys():
        urls_xml.append(f"""  <url>
    <loc>{base}/blog/{slug}</loc>
    <lastmod>{today}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.80</priority>
  </url>""")
    for extra in ("/about", "/contact", "/privacy-policy", "/terms", "/disclaimer"):
        urls_xml.append(f"""  <url>
    <loc>{base}{extra}</loc>
    <lastmod>{today}</lastmod>
    <changefreq>monthly</changefreq>
    <priority>0.65</priority>
  </url>""")
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls_xml) + "\n</urlset>"
    return Response(xml, mimetype="application/xml")

def _safe_http_str(val):
    return val.strip() if (isinstance(val, str) and val.strip().startswith(("http://", "https://"))) else ""

def _safe_int(val):
    if isinstance(val, bool):
        return None
    if isinstance(val, int) and val >= 0:
        return val
    if isinstance(val, dict) and isinstance(val.get("count"), int):
        return val["count"]
    if isinstance(val, str):
        digits = val.strip().replace(",", "")
        if digits.isdigit():
            return int(digits)
    return None

def extract_profile_info(data, platform="instagram", fallback_username=""):
    """Extracts public profile metadata (name, @username, avatar, bio, counts) when returned by the API."""
    info = {
        "username": "",
        "name": "",
        "avatar": "",
        "bio": "",
        "followers": None,
        "following": None,
        "posts_count": None,
        "verified": False,
        "platform": platform
    }

    PROFILE_CONTAINERS = (
        "profile", "user", "author", "owner", "channel", "creator",
        "account", "metadata", "data", "result"
    )

    def inspect_dict(obj, in_profile_node=False, depth=0):
        if not isinstance(obj, dict) or depth > 5:
            return

        if not info["username"]:
            for k in ("username", "uniqueId", "unique_id", "handle", "screen_name", "snapcode_username"):
                v = obj.get(k)
                if isinstance(v, str) and v.strip() and len(v.strip()) <= 60:
                    info["username"] = v.strip().lstrip("@")
                    break

        if not info["name"]:
            name_keys = ("full_name", "display_name", "displayName", "nickname", "author_name", "channel_name", "author")
            if in_profile_node:
                name_keys = name_keys + ("name", "title")
            for k in name_keys:
                v = obj.get(k)
                if isinstance(v, str) and v.strip() and not v.strip().startswith("http"):
                    info["name"] = v.strip()[:80]
                    break

        if not info["avatar"]:
            for k in ("profile_pic_url_hd", "profile_pic_url", "avatar_url", "avatarLarger", "avatarMedium", "avatar", "pfp", "profile_image_url"):
                url = _safe_http_str(obj.get(k))
                if url:
                    info["avatar"] = url
                    break
            if not info["avatar"] and in_profile_node:
                for k in ("picture", "photo", "image", "thumbnail"):
                    url = _safe_http_str(obj.get(k))
                    if url:
                        info["avatar"] = url
                        break

        if not info["bio"]:
            bio_keys = ("biography", "bio", "signature")
            if in_profile_node:
                bio_keys = bio_keys + ("description", "about")
            for k in bio_keys:
                v = obj.get(k)
                if isinstance(v, str) and v.strip():
                    info["bio"] = v.strip()[:220]
                    break

        if info["followers"] is None:
            for k in ("follower_count", "followers_count", "followers", "subscriber_count", "subscribers", "edge_followed_by"):
                n = _safe_int(obj.get(k))
                if n is not None:
                    info["followers"] = n
                    break

        if info["following"] is None:
            for k in ("following_count", "following", "edge_follow"):
                n = _safe_int(obj.get(k))
                if n is not None:
                    info["following"] = n
                    break

        if info["posts_count"] is None:
            for k in ("media_count", "post_count", "posts_count", "video_count", "videoCount", "edge_owner_to_timeline_media"):
                n = _safe_int(obj.get(k))
                if n is not None:
                    info["posts_count"] = n
                    break

        if not info["verified"]:
            if obj.get("is_verified") is True or obj.get("verified") is True:
                info["verified"] = True

        for k in PROFILE_CONTAINERS:
            sub = obj.get(k)
            if isinstance(sub, dict):
                inspect_dict(sub, in_profile_node=(k in ("profile", "user", "author", "owner", "channel", "creator", "account")), depth=depth + 1)

    if isinstance(data, dict):
        inspect_dict(data, in_profile_node=False, depth=0)

    if not info["username"] and fallback_username:
        info["username"] = fallback_username.lstrip("@")

    # Return profile object only if we actually have useful profile metadata
    has_real_profile = any([
        info["avatar"],
        info["bio"],
        info["followers"] is not None,
        info["posts_count"] is not None,
        (info["name"] and info["username"]),
        bool(fallback_username and info["username"])
    ])
    return info if has_real_profile else None

def format_badge_label(mtype, quality="", raw_label="", mode=""):
    """Creates clean, non-redundant badge labels (avoids 'HD Video (HD)')."""
    q = str(quality or "").strip()
    ql = q.lower()
    rl = str(raw_label or "").strip().lower()

    if mtype == "audio" or "audio" in mode.lower() or "mp3" in mode.lower():
        if mtype == "audio":
            if q and any(c.isdigit() for c in q):
                return f"Audio ({q[:16]})"
            return "Audio MP3"

    if mtype == "photo":
        if q and any(c.isdigit() for c in q) and ("x" in ql or "p" in ql):
            return f"HD Photo ({q[:14]})"
        return "HD Thumbnail" if "thumb" in rl else "HD Photo"

    # Video labels
    if "2160" in ql or "4k" in ql:
        return "4K Video"
    if "1440" in ql or "2k" in ql:
        return "2K HD"
    if "1080" in ql:
        return "1080p Full HD"
    if "720" in ql:
        return "720p HD"
    if "480" in ql:
        return "480p SD"
    if "360" in ql:
        return "360p"
    if ql in ("hd", "full hd", "fullhd", "no_watermark", "no watermark", "hd_no_watermark"):
        return "HD Video"
    if ql in ("sd", "low", "standard", "watermark"):
        return "SD Video"
    if q and ql not in ("video", "mp4", "hd video"):
        return f"Video ({q[:16]})"
    if raw_label and rl not in ("hd video", "hd video (hd)", "video"):
        return raw_label[:28]
    return "HD Video"

def extract_media_items(data, mode="Reels", platform="instagram", max_items=MAX_MEDIA_ITEMS):
    items = []
    top_thumb = ""
    top_title = ""

    if isinstance(data, dict):
        top_thumb = (
            _safe_http_str(data.get("thumbnail"))
            or _safe_http_str(data.get("thumbnail_url"))
            or _safe_http_str(data.get("thumb"))
            or _safe_http_str(data.get("picture"))
            or _safe_http_str(data.get("cover"))
        )
        for tk in ("title", "caption", "description"):
            tv = data.get(tk)
            if isinstance(tv, str) and tv.strip():
                top_title = tv.strip()
                break
        if isinstance(data.get("data"), dict):
            d = data["data"]
            top_thumb = (
                top_thumb
                or _safe_http_str(d.get("thumbnail"))
                or _safe_http_str(d.get("thumbnail_url"))
                or _safe_http_str(d.get("cover"))
            )
            if not top_title:
                for tk in ("title", "caption", "description"):
                    tv = d.get(tk)
                    if isinstance(tv, str) and tv.strip():
                        top_title = tv.strip()
                        break

    CONTAINER_KEYS = (
        "medias", "media", "links", "formats", "data", "result", "results", "items",
        "stories", "story", "carousel_media", "posts", "post", "videos", "video_list",
        "snaps", "spotlight", "highlights", "reels", "clips", "aweme_list", "timeline",
        "edges", "node", "children", "attachments", "feed", "list", "entries",
        "photos", "images", "user_posts", "contents"
    )
    STRING_MEDIA_KEYS = {
        "photos": "photo",
        "images": "photo",
        "videos": "video",
        "stories": "video",
        "snaps": "video",
    }

    def quality_score(item):
        lbl = item.get("label", "").lower()
        if "4k" in lbl or "2160" in lbl:
            return 100
        if "2k" in lbl or "1440" in lbl:
            return 95
        if "1080" in lbl:
            return 90
        if "720" in lbl:
            return 82
        if "hd" in lbl:
            return 78
        if "480" in lbl:
            return 60
        if "360" in lbl:
            return 40
        if item.get("type") == "audio":
            return 50
        return 70

    def add_item(url, thumb="", mtype="video", label="", quality="", title=""):
        clean_url = _safe_http_str(url)
        if not clean_url:
            return
        low = clean_url.lower()
        if any(skip in low for skip in ("rapidapi.com", "schema.org", "w3.org")):
            return
        final_thumb = _safe_http_str(thumb) or top_thumb
        final_title = (title.strip() if isinstance(title, str) and title.strip() else top_title)[:120]
        clean_label = format_badge_label(mtype, quality=quality, raw_label=label, mode=mode)

        items.append({
            "url": clean_url,
            "thumb": final_thumb,
            "type": mtype,
            "label": clean_label[:32],
            "title": final_title
        })

    visited = set()

    def parse(obj, cur_thumb="", cur_title="", depth=0):
        if depth > 12 or obj is None:
            return
        obj_id = id(obj)
        if isinstance(obj, (dict, list)):
            if obj_id in visited:
                return
            visited.add(obj_id)

        if isinstance(obj, list):
            for el in obj:
                parse(el, cur_thumb=cur_thumb, cur_title=cur_title, depth=depth + 1)
            return

        if not isinstance(obj, dict):
            return

        # Pick local thumb & title so every post keeps its own caption/preview
        local_thumb = (
            _safe_http_str(obj.get("thumbnail"))
            or _safe_http_str(obj.get("thumbnail_url"))
            or _safe_http_str(obj.get("thumb"))
            or _safe_http_str(obj.get("cover"))
            or _safe_http_str(obj.get("picture"))
            or _safe_http_str(obj.get("display_url"))
            or cur_thumb
        )
        local_title = cur_title
        for tk in ("title", "caption", "description", "text", "desc"):
            tv = obj.get(tk)
            if isinstance(tv, str) and tv.strip() and not tv.strip().startswith("http"):
                local_title = tv.strip()
                break
            elif isinstance(tv, dict) and isinstance(tv.get("text"), str) and tv["text"].strip():
                local_title = tv["text"].strip()
                break

        dl_url = (
            obj.get("url")
            or obj.get("download_url")
            or obj.get("video_url")
            or obj.get("hd_url")
            or obj.get("play")
            or obj.get("wmplay")
            or obj.get("image_url")
            or obj.get("link")
        )
        raw_type = str(obj.get("type") or obj.get("media_type") or obj.get("extension") or obj.get("ext") or "").lower()
        quality = str(obj.get("quality") or obj.get("resolution") or obj.get("format") or obj.get("label") or "").strip()

        if isinstance(dl_url, str) and dl_url.strip().startswith(("http://", "https://")):
            low_url = dl_url.lower()
            is_profile_link = any(
                p in low_url for p in (
                    "instagram.com/", "tiktok.com/@", "snapchat.com/add/",
                    "youtube.com/@", "facebook.com/", "twitter.com/", "x.com/"
                )
            ) and not any(ext in low_url for ext in (".mp4", ".mp3", ".m4a", ".jpg", ".jpeg", ".png", ".webp", ".webm", "cdn", "googlevideo", "sc-cdn", "fbcdn", "twimg", "tiktokcdn"))

            if not is_profile_link:
                if "audio" in raw_type or "mp3" in raw_type or "m4a" in raw_type or ".mp3" in low_url or ".m4a" in low_url:
                    mtype = "audio"
                elif "image" in raw_type or "photo" in raw_type or "jpg" in raw_type or "png" in raw_type or "webp" in raw_type or any(x in low_url for x in (".jpg", ".jpeg", ".png", ".webp")):
                    mtype = "photo"
                else:
                    mtype = "video"
                add_item(dl_url, local_thumb, mtype, quality=quality, title=local_title)

        for special_key, stype, slabel in (
            ("hd", "video", "HD Video"),
            ("sd", "video", "SD Video"),
            ("hdplay", "video", "HD Video"),
            ("video", "video", "HD Video"),
            ("audio", "audio", "Audio MP3"),
            ("music", "audio", "Audio MP3"),
            ("image", "photo", "HD Photo"),
            ("display_url", "photo", "HD Photo"),
        ):
            val = obj.get(special_key)
            if isinstance(val, str) and val.strip().startswith(("http://", "https://")) and val != dl_url:
                # Skip plain HTML profile URLs
                if special_key == "video" and not any(x in val.lower() for x in (".mp4", ".webm", "cdn", "video", "googlevideo")):
                    continue
                add_item(val, local_thumb, stype, label=slabel, title=local_title)

        for key in CONTAINER_KEYS:
            if key not in obj:
                continue
            val = obj[key]
            if isinstance(val, dict):
                parse(val, cur_thumb=local_thumb, cur_title=local_title, depth=depth + 1)
            elif isinstance(val, list):
                if key in STRING_MEDIA_KEYS:
                    for el in val:
                        if isinstance(el, str) and el.startswith(("http://", "https://")):
                            add_item(el, local_thumb, STRING_MEDIA_KEYS[key], title=local_title)
                        elif isinstance(el, dict):
                            parse(el, cur_thumb=local_thumb, cur_title=local_title, depth=depth + 1)
                else:
                    parse(val, cur_thumb=local_thumb, cur_title=local_title, depth=depth + 1)

    parse(data, cur_thumb=top_thumb, cur_title=top_title, depth=0)

    if "thumb" in mode.lower() and top_thumb:
        items.insert(0, {
            "url": top_thumb,
            "thumb": top_thumb,
            "type": "photo",
            "label": "HD Thumbnail",
            "title": top_title[:120]
        })

    unique = []
    seen_urls = set()
    label_counts = {}
    for it in items:
        if it["url"] in seen_urls:
            continue
        # Only limit repeated exact quality variants on YouTube single-video responses
        if platform == "youtube" and len(items) <= 30:
            lbl_key = (it["type"], it["label"].lower())
            if label_counts.get(lbl_key, 0) >= 3:
                continue
            label_counts[lbl_key] = label_counts.get(lbl_key, 0) + 1
        seen_urls.add(it["url"])
        unique.append(it)

    if "audio" in mode.lower() or "mp3" in mode.lower():
        unique.sort(key=lambda x: (0 if x["type"] == "audio" else 1, -quality_score(x)))
    elif platform in ("snapchat", "instagram", "tiktok") and len(unique) > 4:
        # Keep natural chronological/feed order for multi-post profile responses (videos/photos first)
        unique.sort(key=lambda x: (0 if x["type"] in ("video", "photo") else 1))
    else:
        unique.sort(key=lambda x: (0 if x["type"] == "video" else (1 if x["type"] == "photo" else 2), -quality_score(x)))

    total_found = len(unique)
    return unique[:max_items], total_found

def call_rapidapi(endpoint, host, keys, target_url, preferred_method="AUTO"):
    last_error = "Media nahi mila. Check karein ki account Public ho aur link sahi ho."
    for key in keys:
        headers = {
            "x-rapidapi-key": key,
            "x-rapidapi-host": host,
            "Content-Type": "application/json"
        }
        if preferred_method in ("GET", "POST"):
            methods_to_try = [preferred_method, "GET" if preferred_method == "POST" else "POST"]
        else:
            methods_to_try = ["POST", "GET"] if any(t in endpoint.lower() for t in ("autolink", "all-in-one", "v1/social")) else ["GET", "POST"]

        for method in methods_to_try:
            try:
                if method == "POST":
                    res = requests.post(endpoint, headers=headers, json={"url": target_url}, timeout=25)
                else:
                    res = requests.get(endpoint, headers=headers, params={"url": target_url}, timeout=25)

                if res.status_code == 405:
                    continue
                if res.status_code in (401, 403):
                    last_error = "API key invalid ya subscribe nahi hai. Render Environment Variables check karein."
                    break
                if res.status_code == 429:
                    last_error = "API rate limit poori ho gayi hai. Thodi der baad try karein ya API plan check karein."
                    break
                if res.status_code != 200:
                    continue

                return res.json(), None
            except Exception as e:
                last_error = f"Server connection issue: {str(e)}"
                continue
    return None, last_error

@app.route("/api/download", methods=["POST"])
def fetch_media():
    data = request.get_json() or {}
    user_input = data.get("url", "").strip()
    platform = data.get("platform", "instagram").strip().lower()
    mode = data.get("type", "Reels").strip()

    if not user_input:
        return jsonify({"success": False, "error": "Please paste a valid link or enter a public @username."}), 400

    api_keys = get_api_keys("RAPIDAPI_KEY")
    if not api_keys:
        return jsonify({"success": False, "error": "Server mein RAPIDAPI_KEY set nahi hai. Render Environment Variables check karein."}), 500

    is_username_input = False
    clean_user = ""
    clean_input = user_input
    if not user_input.startswith(("http://", "https://")):
        clean_user = re.sub(r"[^a-zA-Z0-9._-]", "", user_input.lstrip("@").strip("/"))
        if not clean_user:
            return jsonify({"success": False, "error": "Valid link ya public @username enter karein."}), 400
        is_username_input = True
        if platform == "snapchat":
            clean_input = f"https://www.snapchat.com/add/{clean_user}"
        elif platform == "tiktok":
            clean_input = f"https://www.tiktok.com/@{clean_user}"
        elif platform == "youtube":
            clean_input = f"https://www.youtube.com/@{clean_user}"
        elif platform == "twitter":
            clean_input = f"https://twitter.com/{clean_user}"
        elif platform == "threads":
            clean_input = f"https://www.threads.net/@{clean_user}"
        elif platform == "facebook":
            clean_input = f"https://www.facebook.com/{clean_user}"
        elif platform == "pinterest":
            clean_input = f"https://www.pinterest.com/{clean_user}/"
        elif platform == "reddit":
            clean_input = f"https://www.reddit.com/user/{clean_user}/"
        elif platform == "linkedin":
            clean_input = f"https://www.linkedin.com/in/{clean_user}/"
        elif mode.lower() in ("story", "story viewer", "stories"):
            clean_input = f"https://www.instagram.com/stories/{clean_user}/"
        else:
            clean_input = f"https://www.instagram.com/{clean_user}/"

    raw_response = None
    res_json, last_error = call_rapidapi(RAPIDAPI_ENDPOINT, RAPIDAPI_HOST, api_keys, clean_input, RAPIDAPI_METHOD)
    media_list = []
    total_found = 0
    if res_json:
        raw_response = res_json
        media_list, total_found = extract_media_items(res_json, mode=mode, platform=platform)

    # Fallback: x.com -> twitter.com
    if not media_list and "x.com/" in clean_input.lower():
        tw_url = re.sub(r"https?://(www\.)?x\.com/", "https://twitter.com/", clean_input, flags=re.I)
        res_json2, _ = call_rapidapi(RAPIDAPI_ENDPOINT, RAPIDAPI_HOST, api_keys, tw_url, RAPIDAPI_METHOD)
        if res_json2:
            raw_response = res_json2
            media_list, total_found = extract_media_items(res_json2, mode=mode, platform="twitter")

    # Dedicated Instagram @username / Story Backup API
    if not media_list and (platform == "instagram" or "instagram.com" in clean_input.lower()):
        ig_keys = get_api_keys("IG_RAPIDAPI_KEY") or api_keys
        if IG_RAPIDAPI_HOST and IG_RAPIDAPI_HOST != RAPIDAPI_HOST:
            ig_json, ig_err = call_rapidapi(IG_RAPIDAPI_ENDPOINT, IG_RAPIDAPI_HOST, ig_keys, clean_input, "GET")
            if ig_json:
                raw_response = ig_json
                media_list, total_found = extract_media_items(ig_json, mode=mode, platform="instagram")
            elif ig_err and not last_error:
                last_error = ig_err

    # Optional Dedicated Snapchat @username / Profile Backup API
    if not media_list and platform == "snapchat" and SNAP_RAPIDAPI_HOST and SNAP_RAPIDAPI_ENDPOINT:
        snap_json, _ = call_rapidapi(SNAP_RAPIDAPI_ENDPOINT, SNAP_RAPIDAPI_HOST, api_keys, clean_input, "GET")
        if snap_json:
            raw_response = snap_json
            media_list, total_found = extract_media_items(snap_json, mode=mode, platform="snapchat")

    # Optional Dedicated TikTok @username / Profile Backup API
    if not media_list and platform == "tiktok" and TIKTOK_RAPIDAPI_HOST and TIKTOK_RAPIDAPI_ENDPOINT:
        tt_json, _ = call_rapidapi(TIKTOK_RAPIDAPI_ENDPOINT, TIKTOK_RAPIDAPI_HOST, api_keys, clean_input, "GET")
        if tt_json:
            raw_response = tt_json
            media_list, total_found = extract_media_items(tt_json, mode=mode, platform="tiktok")

    # Optional Dedicated YouTube @channel Backup API
    if not media_list and platform == "youtube" and YT_RAPIDAPI_HOST and YT_RAPIDAPI_ENDPOINT:
        yt_json, _ = call_rapidapi(YT_RAPIDAPI_ENDPOINT, YT_RAPIDAPI_HOST, api_keys, clean_input, "GET")
        if yt_json:
            raw_response = yt_json
            media_list, total_found = extract_media_items(yt_json, mode=mode, platform="youtube")

    profile = extract_profile_info(raw_response, platform=platform, fallback_username=clean_user) if raw_response else None

    if media_list or (profile and profile.get("avatar")):
        return jsonify({
            "success": True,
            "platform": platform,
            "mode": mode,
            "is_profile_view": is_username_input or bool(profile),
            "profile": profile,
            "count": len(media_list),
            "total_found": total_found,
            "truncated": total_found > len(media_list),
            "media": media_list
        })

    hint = ""
    if is_username_input and platform not in ("instagram", "snapchat"):
        hint = " Is platform par agar sirf @username se feed nahi mil raha, to public post/video ka direct link paste karein."
    return jsonify({"success": False, "error": f"{last_error}{hint}"}), 404

@app.route("/api/proxy-download")
def proxy_download():
    file_url = request.args.get("url", "").strip()
    media_type = request.args.get("type", "video").strip().lower()
    platform = re.sub(r"[^a-zA-Z0-9]", "", request.args.get("platform", "Media")) or "Media"

    if not file_url or not is_safe_public_url(file_url):
        return "Invalid or blocked URL", 400

    try:
        if media_type == "audio" and shutil.which("ffmpeg"):
            cmd = ["ffmpeg", "-i", file_url, "-vn", "-ab", "192k", "-f", "mp3", "pipe:1"]
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            return Response(
                proc.stdout,
                mimetype="audio/mpeg",
                headers={"Content-Disposition": f"attachment; filename={SITE_NAME}_{platform}_Audio.mp3"}
            )

        dl_headers = {
            "User-Agent": "Mozilla/5.0 (Linux; Android 13; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36",
            "Accept": "*/*"
        }

        current_url = file_url
        r = None
        for _ in range(4):
            if not is_safe_public_url(current_url):
                return "Blocked redirect URL", 403
            r = requests.get(current_url, headers=dl_headers, stream=True, timeout=35, allow_redirects=False)
            if r.status_code in (301, 302, 303, 307, 308):
                loc = r.headers.get("Location", "").strip()
                r.close()
                if not loc:
                    return "Invalid redirect", 502
                current_url = urljoin(current_url, loc)
                continue
            break

        if r is None or r.status_code >= 400:
            return "Download failed. Please tap Open to save directly.", 502

        ext = "jpg" if media_type == "photo" else ("mp3" if media_type == "audio" else "mp4")
        content_type = "audio/mpeg" if media_type == "audio" else r.headers.get("Content-Type", "application/octet-stream")
        headers = {
            "Content-Disposition": f"attachment; filename={SITE_NAME}_{platform}_HD.{ext}",
            "Content-Type": content_type
        }
        return Response(r.iter_content(chunk_size=16384), headers=headers)
    except Exception:
        return "Download failed. Please tap Open to save directly.", 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
