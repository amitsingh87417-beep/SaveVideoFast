SaveVideoFast — All-in-One HD Downloader (GitHub + Render + Custom Domain Ready)
================================================================================
Official Instagram: https://www.instagram.com/sumitsingh_2157/

1. Dynamic Auto-Domain Sitemap:
   - /sitemap.xml aur /robots.txt apne aap aapke live domain (Render ya Custom Domain
     jaise savevideofast.online / savevideofast.in) ke saath update ho jaate hain!
   - Isme total 23 pages (saare platform pages + blog guides + legal pages) included hain.

2. GitHub + Render Deploy:
   - Is ZIP ko extract karein aur saari files GitHub repo mein upload/replace kar dein.
   - Render par Build Command: pip install -r requirements.txt
   - Start Command: gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 120

3. Render Environment Variables:
   - SITE_NAME          = SaveVideoFast
   - IG_HANDLE          = sumitsingh_2157
   - RAPIDAPI_HOST      = social-download-all-in-one.p.rapidapi.com
   - RAPIDAPI_ENDPOINT  = https://social-download-all-in-one.p.rapidapi.com/v1/social/autolink
   - RAPIDAPI_METHOD    = POST
   - RAPIDAPI_KEY       = 1st email ki key (RAPIDAPI_KEY_2 se RAPIDAPI_KEY_15 tak add karein)

   Optional (Instagram @username Story Backup):
   - IG_RAPIDAPI_HOST     = instagram-downloader-download-instagram-stories-videos4.p.rapidapi.com
   - IG_RAPIDAPI_ENDPOINT = https://instagram-downloader-download-instagram-stories-videos4.p.rapidapi.com/convert
   - IG_RAPIDAPI_KEY      = Instagram API key
