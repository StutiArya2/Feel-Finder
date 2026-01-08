import os
import urllib.parse
import requests
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

# Load env (UTF-8 to avoid Windows Unicode issues)
load_dotenv(encoding="utf-8")

API_VERSION = "v24.0"  # use latest you tested
API_URL = f"https://graph.facebook.com/{API_VERSION}/"

app = Flask(__name__)
CORS(app)


# --------------- Helpers ---------------

def get_token() -> str | None:
    """Read ACCESS_TOKEN from env each time (lets you rotate without code edits)."""
    return os.getenv("ACCESS_TOKEN")


def graph_get(path: str, params: dict) -> dict:
    """Convenience wrapper with simple error surfacing."""
    url = f"{API_URL}{path.lstrip('/')}"
    r = requests.get(url, params=params, timeout=30)
    try:
        data = r.json()
    except Exception:
        return {"error": f"Non-JSON response from Graph: {r.text[:200]}"}
    return data


def resolve_url_to_object_id(url: str) -> str | None:
    """
    For weird links (share/p, pfbid...), ask Graph which OG object this URL maps to.
    Returns an id like 'PAGEID_POSTID' or a numeric object id, or None.
    """
    token = get_token()
    if not token:
        return None
    enc = urllib.parse.quote(url, safe="")
    data = graph_get("/", {
        "id": url,                         # Graph accepts raw url in 'id'
        "fields": "og_object{id}",         # ask for OG object id
        "access_token": token
    })
    og = data.get("og_object") if isinstance(data, dict) else None
    return og.get("id") if isinstance(og, dict) else None


def extract_post_id(post_link: str) -> str | None:
    """
    Return a Graph object id usable with /{id}/comments.
    Prefer composite 'PAGEID_POSTID'. Handles:
      - /{page_id}/posts/{post_id}
      - permalink.php?story_fbid={post_id}&id={page_id}
      - raw 'PAGEID_POSTID'
      - raw numeric {post_id} (we'll prefix page_id from token if possible)
    """
    link = (post_link or "").strip()

    # already composite
    if "_" in link and all(part.isdigit() for part in link.split("_")):
        return link

    # /{page_id}/posts/{post_id}
    if "/posts/" in link:
        before, after = link.split("/posts/", 1)
        page_id = before.rstrip("/").split("/")[-1]
        post_id = after.split("/")[0]
        if page_id.isdigit() and post_id.isdigit():
            return f"{page_id}_{post_id}"

    # permalink.php?story_fbid={post_id}&id={page_id}
    if "permalink.php" in link and "story_fbid=" in link and "&id=" in link:
        post_id = link.split("story_fbid=")[1].split("&")[0]
        page_id = link.split("&id=")[1].split("&")[0]
        if page_id.isdigit() and post_id.isdigit():
            return f"{page_id}_{post_id}"

    # raw numeric post id? try to prefix with page id from token
    tail = link.rstrip("/").split("/")[-1]
    if tail.isdigit():
        # try to fetch page id from /me (works if you're using a PAGE token)
        try:
            token = os.getenv("ACCESS_TOKEN")
            me = requests.get(
                f"{API_URL}me",
                params={"fields": "id", "access_token": token},
                timeout=15,
            ).json()
            page_id = (me or {}).get("id", "")
            if page_id.isdigit():
                return f"{page_id}_{tail}"
        except Exception:
            pass
        # fall back to just returning the numeric id (may hit #12)
        return tail

    # last resort: cannot resolve
    return None


def fetch_comments(post_link: str) -> list | dict:
    """
    Returns a list of comment objects or {'error': msg}.
    """
    token = get_token()
    if not token:
        return {"error": "Server missing ACCESS_TOKEN. Set it in .env and restart."}

    post_id = extract_post_id(post_link)
    if not post_id:
        return {"error": "Could not extract/resolve a valid Facebook post ID from the link."}

    url = f"{API_URL}{post_id}/comments"
    params = {
        "access_token": token,
        "limit": 100,                # page size
        "summary": "true",           # lets Graph include total_count
        "filter": "toplevel"         # only top-level comments (optional)
        # Add 'fields' if you want specific fields, e.g., "message,from,created_time"
    }

    comments = []
    while True:
        data = graph_get(f"{post_id}/comments", params)
        if "error" in data:
            # bubble up Facebook's error message
            err = data["error"]
            msg = err.get("message") if isinstance(err, dict) else str(err)
            return {"error": msg}

        comments.extend(data.get("data", []))
        next_url = data.get("paging", {}).get("next")
        if not next_url:
            break

        # For next page, clear params and follow 'next'
        # (Graph gives full URL; simpler to request it directly)
        r = requests.get(next_url, timeout=30)
        data = r.json()
        if "error" in data:
            err = data["error"]
            msg = err.get("message") if isinstance(err, dict) else str(err)
            return {"error": msg}
        comments.extend(data.get("data", []))
        # Update params to keep loop logic consistent if there's another 'next'
        params = {}  # not used anymore since we follow 'next' URLs directly
        # If more pages, loop will continue when we re-check 'next_url' in the next iteration
        if not data.get("paging", {}).get("next"):
            break

    return comments


def analyze_emotions(comments: list) -> dict:
    """
    Very simple keyword bucketing. Replace with real NLP when ready.
    """
    emotion_keywords = {
        "positive": ["good", "great", "love", "happy", "excellent", "awesome", "nice"],
        "negative": ["bad", "hate", "angry", "sad", "terrible", "worst", "awful"],
        "neutral":  ["okay", "fine", "normal", "average", "meh"]
    }
    counts = {"positive": 0, "negative": 0, "neutral": 0}

    for c in comments:
        text = (c.get("message") or "").lower()
        if any(w in text for w in emotion_keywords["positive"]):
            counts["positive"] += 1
        elif any(w in text for w in emotion_keywords["negative"]):
            counts["negative"] += 1
        else:
            counts["neutral"] += 1

    overall = max(counts, key=counts.get) if sum(counts.values()) else "neutral"
    return {"emotion_distribution": counts, "overall_emotion": overall}


# --------------- Routes ---------------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/fetch_comments", methods=["POST"])
def fetch_comments_route():
    payload = request.get_json(silent=True) or {}
    post_link = payload.get("post_link", "").strip()

    if not post_link:
        return jsonify({"error": "Post link (or post id) is required."}), 400

    comments = fetch_comments(post_link)
    if isinstance(comments, dict) and "error" in comments:
        # Return the real reason to the frontend
        return jsonify(comments), 400

    result = analyze_emotions(comments)
    return jsonify(result), 200



if __name__ == "__main__":
    # Helpful during dev: print first chars of token so you know which one is loaded
    tk = get_token() or ""
    print("Using ACCESS_TOKEN starts with:", tk[:10], "..." if tk else "(missing)")
    app.run(debug=True)
