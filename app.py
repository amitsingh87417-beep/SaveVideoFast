import os
import re
import shutil
import subprocess
from urllib.parse import urlparse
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

# Optional Dedicated Snapchat / TikTok @username Backup APIs (same RapidAPI key works if subscribed)
SNAP_RAPIDAPI_HOST = os.environ.get("SNAP_RAPIDAPI_HOST", "").strip()
SNAP_RAPIDAPI_ENDPOINT = os.environ.get("SNAP_RAPIDAPI_ENDPOINT", "").strip()
TIKTOK_RAPIDAPI_HOST = os.environ.get("TIKTOK_RAPIDAPI_HOST", "").strip()
TIKTOK_RAPIDAPI_ENDPOINT = os.environ.get("TIKTOK_RAPIDAPI_ENDPOINT", "").strip()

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

def extract_media_items(data, mode="Reels", platform="instagram"):
    items = []
    top_thumb = ""
    top_title = ""

    if isinstance(data, dict):
        top_thumb = data.get("thumbnail") or data.get("thumbnail_url") or data.get("thumb") or data.get("picture") or data.get("cover") or ""
        top_title = data.get("title") or data.get("caption") or data.get("author") or ""
        if isinstance(data.get("data"), dict):
            top_thumb = top_thumb or data["data"].get("thumbnail") or data["data"].get("thumbnail_url") or data["data"].get("cover") or ""
            top_title = top_title or data["data"].get("title") or ""

    def quality_score(item):
        lbl = item.get("label", "").lower()
        if "2160" in lbl or "4k" in lbl:
            return 100
        if "1080" in lbl:
            return 90
        if "720" in lbl or "hd" in lbl:
            return 80
        if "480" in lbl:
            return 60
        if "360" in lbl:
            return 40
        if item.get("type") == "audio":
            return 50
        return 70

    def add_item(url, thumb="", mtype="video", label="", quality=""):
        if not url or not isinstance(url, str) or not url.startswith("http"):
            return
        low = url.lower()
        if any(skip in low for skip in ("rapidapi.com", "schema.org")):
            return
        final_thumb = thumb if (isinstance(thumb, str) and thumb.startswith("http")) else (top_thumb if isinstance(top_thumb, str) else "")

        if "audio" in mode.lower() or "mp3" in mode.lower():
            if mtype == "audio":
                label = quality or "Audio (MP3)"
        elif not label:
            if mtype == "photo":
                label = quality or "HD Photo"
            elif mtype == "audio":
                label = quality or "Audio MP3"
            else:
                label = quality or "HD Video"

        items.append({
            "url": url,
            "thumb": final_thumb,
            "type": mtype,
            "label": str(label)[:36],
            "title": str(top_title)[:100] if isinstance(top_title, str) else ""
        })

    def parse(obj):
        if isinstance(obj, list):
            for el in obj:
                parse(el)
        elif isinstance(obj, dict):
            dl_url = (
                obj.get("url")
                or obj.get("download_url")
                or obj.get("video_url")
                or obj.get("hd")
                or obj.get("sd")
                or obj.get("image_url")
                or obj.get("link")
            )
            thumb = obj.get("thumbnail") or obj.get("thumbnail_url") or obj.get("thumb") or obj.get("cover") or obj.get("picture") or ""
            raw_type = str(obj.get("type") or obj.get("media_type") or obj.get("extension") or obj.get("ext") or "").lower()
            quality = str(obj.get("quality") or obj.get("resolution") or obj.get("format") or obj.get("label") or "").strip()

            if isinstance(dl_url, str) and dl_url.startswith("http"):
                low_url = dl_url.lower()
                if "audio" in raw_type or "mp3" in raw_type or "m4a" in raw_type or ".mp3" in low_url or ".m4a" in low_url:
                    mtype = "audio"
                    lbl = f"Audio {quality}".strip() if quality else "Audio MP3"
                elif "image" in raw_type or "photo" in raw_type or "jpg" in raw_type or "png" in raw_type or "webp" in raw_type or any(x in low_url for x in (".jpg", ".jpeg", ".png", ".webp")):
                    mtype = "photo"
                    lbl = f"HD Photo {quality}".strip() if quality else "HD Photo"
                else:
                    mtype = "video"
                    lbl = f"HD Video ({quality})" if quality and "video" not in quality.lower() else (quality or "HD Video")
                add_item(dl_url, thumb, mtype, lbl, quality)

            for special_key, stype, slabel in (
                ("hd", "video", "Full HD Video"),
                ("sd", "video", "Standard Video"),
                ("video", "video", "HD Video"),
                ("audio", "audio", "Audio MP3"),
                ("music", "audio", "Audio MP3"),
                ("image", "photo", "HD Photo"),
            ):
                val = obj.get(special_key)
                if isinstance(val, str) and val.startswith("http") and val != dl_url:
                    add_item(val, thumb, stype, slabel)

            for key in ("medias", "media", "links", "formats", "data", "result", "results", "items", "stories", "carousel_media"):
                if key in obj and isinstance(obj[key], (list, dict)):
                    parse(obj[key])

    parse(data)

    if "thumb" in mode.lower() and top_thumb and isinstance(top_thumb, str) and top_thumb.startswith("http"):
        items.insert(0, {
            "url": top_thumb,
            "thumb": top_thumb,
            "type": "photo",
            "label": "HD Thumbnail",
            "title": str(top_title)[:100] if isinstance(top_title, str) else ""
        })

    unique = []
    seen_urls = set()
    label_counts = {}
    for it in items:
        if it["url"] in seen_urls:
            continue
        lbl_key = (it["type"], it["label"].lower())
        if label_counts.get(lbl_key, 0) >= 2 and platform == "youtube":
            continue
        seen_urls.add(it["url"])
        label_counts[lbl_key] = label_counts.get(lbl_key, 0) + 1
        unique.append(it)

    if "audio" in mode.lower() or "mp3" in mode.lower():
        unique.sort(key=lambda x: (0 if x["type"] == "audio" else 1, -quality_score(x)))
    else:
        unique.sort(key=lambda x: (0 if x["type"] == "video" else (1 if x["type"] == "photo" else 2), -quality_score(x)))

    return unique[:12]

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
                    last_error = "API key subscribe nahi hai ya invalid hai. Render mein RAPIDAPI_KEY aur RAPIDAPI_HOST check karein."
                    break
                if res.status_code == 429:
                    last_error = "API key ki free limit khatam ho gayi hai. Nayi key add karein."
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
        elif mode.lower() in ("story", "story viewer", "stories"):
            clean_input = f"https://www.instagram.com/stories/{clean_user}/"
        else:
            clean_input = f"https://www.instagram.com/{clean_user}/"

    res_json, last_error = call_rapidapi(RAPIDAPI_ENDPOINT, RAPIDAPI_HOST, api_keys, clean_input, RAPIDAPI_METHOD)
    media_list = extract_media_items(res_json, mode=mode, platform=platform) if res_json else []

    if not media_list and "x.com/" in clean_input.lower():
        tw_url = re.sub(r"https?://(www\.)?x\.com/", "https://twitter.com/", clean_input, flags=re.I)
        res_json2, _ = call_rapidapi(RAPIDAPI_ENDPOINT, RAPIDAPI_HOST, api_keys, tw_url, RAPIDAPI_METHOD)
        if res_json2:
            media_list = extract_media_items(res_json2, mode=mode, platform="twitter")

    # Dedicated Instagram @username / Story Backup API
    if not media_list and (platform == "instagram" or "instagram.com" in clean_input.lower()):
        ig_keys = get_api_keys("IG_RAPIDAPI_KEY") or api_keys
        if IG_RAPIDAPI_HOST and IG_RAPIDAPI_HOST != RAPIDAPI_HOST:
            ig_json, ig_err = call_rapidapi(IG_RAPIDAPI_ENDPOINT, IG_RAPIDAPI_HOST, ig_keys, clean_input, "GET")
            if ig_json:
                media_list = extract_media_items(ig_json, mode=mode, platform="instagram")
            elif ig_err and not last_error:
                last_error = ig_err

    # Optional Dedicated Snapchat @username Backup API
    if not media_list and platform == "snapchat" and SNAP_RAPIDAPI_HOST and SNAP_RAPIDAPI_ENDPOINT:
        snap_json, _ = call_rapidapi(SNAP_RAPIDAPI_ENDPOINT, SNAP_RAPIDAPI_HOST, api_keys, clean_input, "GET")
        if snap_json:
            media_list = extract_media_items(snap_json, mode=mode, platform="snapchat")

    # Optional Dedicated TikTok @username Backup API
    if not media_list and platform == "tiktok" and TIKTOK_RAPIDAPI_HOST and TIKTOK_RAPIDAPI_ENDPOINT:
        tt_json, _ = call_rapidapi(TIKTOK_RAPIDAPI_ENDPOINT, TIKTOK_RAPIDAPI_HOST, api_keys, clean_input, "GET")
        if tt_json:
            media_list = extract_media_items(tt_json, mode=mode, platform="tiktok")

    if media_list:
        return jsonify({
            "success": True,
            "platform": platform,
            "mode": mode,
            "count": len(media_list),
            "media": media_list
        })

    return jsonify({"success": False, "error": last_error}), 404

@app.route("/api/proxy-download")
def proxy_download():
    file_url = request.args.get("url", "").strip()
    media_type = request.args.get("type", "video").strip().lower()
    platform = re.sub(r"[^a-zA-Z0-9]", "", request.args.get("platform", "Media")) or "Media"

    if not file_url or not file_url.startswith(("http://", "https://")):
        return "Invalid or missing URL", 400

    parsed = urlparse(file_url)
    if parsed.hostname in ("localhost", "127.0.0.1", "0.0.0.0"):
        return "Blocked URL", 403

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
        r = requests.get(file_url, headers=dl_headers, stream=True, timeout=35)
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
