# Case 1 Auto-Upload Setup (1 YouTube + 1 Instagram + 1 Facebook)

Your GitHub Actions workflow (`.github/workflows/daily_reels.yml`) already generates **2 Kisan Badlega MP4 reels daily at 9:00 AM IST** in the cloud and calls `scripts/auto_upload.py`.

To enable automatic uploading, add these **GitHub Repository Secrets** (`Repo → Settings → Secrets and variables → Actions → New repository secret`):

---

## 1. YouTube Shorts (3 Secrets)
- `YT_CLIENT_ID`
- `YT_CLIENT_SECRET`
- `YT_REFRESH_TOKEN`
- *(Optional)* `YT_PRIVACY`: `public` (default) or `private`

**How to get them (1-time, 3 minutes):**
1. Open [Google Cloud Console](https://console.cloud.google.com/) → Create/select project → Enable **YouTube Data API v3**.
2. Go to **APIs & Services → Credentials → Create Credentials → OAuth client ID** (Application type: **Web application**, Authorized redirect URI: `https://developers.google.com/oauthplayground`).
3. Open [OAuth 2.0 Playground](https://developers.google.com/oauthplayground) → Click Gear ⚙️ → Check **"Use your own OAuth credentials"** → paste Client ID & Secret.
4. Select scope: `https://www.googleapis.com/auth/youtube.upload` → Authorize with your YouTube channel Google account → **Exchange authorization code for tokens** → Copy **Refresh token**.

---

## 2. Instagram Reels + Facebook Page Reels (3 Secrets)
- `META_ACCESS_TOKEN` (Long-Lived Page Access Token)
- `IG_USER_ID` (Instagram Business Account ID linked to your Facebook Page)
- `FB_PAGE_ID` (Facebook Page ID)

**How to get them (1-time, 5 minutes):**
1. Convert your Instagram to a **Professional/Business** account and link it to your **Facebook Page**.
2. Open [Meta for Developers](https://developers.facebook.com/) → Create App (Business) → Add **Instagram Graph API** & **Facebook Login**.
3. Open **Graph API Explorer** → Select permissions: `pages_manage_posts`, `pages_read_engagement`, `instagram_basic`, `instagram_content_publish` → Generate token → Exchange for a **Long-Lived Page Access Token** (lasts 60 days / never-expiring system user token in Business Manager).
4. Query `/me/accounts` to get `FB_PAGE_ID` and `/{FB_PAGE_ID}?fields=instagram_business_account` to get `IG_USER_ID`.

---

## Safe Skip Behavior
If you only add YouTube secrets first, `scripts/auto_upload.py` will upload to **YouTube Shorts** and cleanly skip Instagram/Facebook until you add those secrets.
