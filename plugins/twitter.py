import re
from datetime import datetime, timedelta, UTC

from util import hook
from utilities.request import get_json

FXTWITTER_API = "https://api.fxtwitter.com"
TWEET_RE = (r"https?://(twitter|x).com/([-_a-zA-Z0-9]+)/status/(\d+)", re.I)
PROFILE_RE = (r"https?://(twitter|x).com/([-_a-zA-Z0-9]+)(?=$|/[^s])", re.I)
CHAR_LIMIT = 340


def fx_get(path):
    """Fetch from the fxtwitter api. Returns (data, None) or (None, error)."""
    try:
        data = get_json(FXTWITTER_API + path)
    except Exception as e:
        print(f"fxtwitter error: {e}")
        return None, "api error"

    if data.get("code") != 200:
        return None, data.get("message", "api error").lower().replace("_", " ")

    return data, None


def get_tweet(id):
    data, error = fx_get("/i/status/" + id)
    if error:
        return error

    tweet = data["tweet"]
    user_handle = tweet["author"]["screen_name"]
    user_name = tweet["author"]["name"]
    text = (tweet.get("text") or "").replace("\n", "  ")
    likes = tweet.get("likes") or 0
    retweets = tweet.get("retweets") or 0

    tweet_date = datetime.fromtimestamp(tweet["created_timestamp"], UTC)
    delta = datetime.now(UTC) - tweet_date

    if delta > timedelta(weeks=1):
        formatted_date = tweet_date.strftime("%Y-%m-%d")
    else:
        days = delta.days
        hours, remainder = divmod(delta.seconds, 3600)
        minutes, _ = divmod(remainder, 60)
        if days > 0:
            formatted_date = f"{days}d {hours}h ago"
        elif hours > 0:
            formatted_date = f"{hours}h {minutes}m ago"
        else:
            formatted_date = f"{minutes}m ago"

    if likes == 0 and retweets == 0:
        stats = f"{formatted_date}"
    else:
        stats = f"{formatted_date}, ❤ {likes:,}, ↻ {retweets:,}"

    if len(text) > CHAR_LIMIT:
        text = text[:CHAR_LIMIT] + "..."

    return f"@\x02{user_handle}\x02 ({user_name}): {text} ({stats})"


def get_profile(id):
    data, error = fx_get("/" + id.strip().lstrip("@"))
    if error:
        return error

    user = data["user"]
    user_handle = user["screen_name"]
    user_name = user["name"]
    desc = (user.get("description") or "").replace("\n", "  ")

    if len(desc) > CHAR_LIMIT:
        desc = desc[:CHAR_LIMIT] + "..."

    return f"@\x02{user_handle}\x02 ({user_name}) {desc}"


@hook.regex(*TWEET_RE)
def tweet_url(match):
    # url_user = match.group(2)
    url_id = match.group(3)

    output = get_tweet(url_id)
    return f"[Twitter] {output}"


@hook.regex(*PROFILE_RE)
def profile_url(match):
    url_user = match.group(2)

    output = get_profile(url_user)
    return f"[Twitter] {output}"


@hook.command("tw")
@hook.command("twatter")
@hook.command("twinfo")
@hook.command("twuser")
@hook.command
def twitter(inp):
    """twitter <user> -- Gets profile name and description on <user>."""
    output = get_profile(inp)
    return f"[Twitter] {output}"
