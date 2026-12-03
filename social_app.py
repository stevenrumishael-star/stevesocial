import streamlit as st
from supabase import create_client, ClientOptions
from datetime import datetime, timezone, timedelta
import time
import re
import random
from collections import Counter

st.set_page_config(page_title="SteveSocial 2.0", page_icon="🎵", layout="centered")

# --- MODERN DARK NEON SUPER-APP CSS ---
st.markdown("""
<style>
    div[data-testid="stToolbar"] { display: none !important; }
    .stApp {
        background-color: #000000;
        color: #FFFFFF;
    }
    label, p, span, div {
        color: #FFFFFF;
    }
    div.stButton > button[kind="primary"], div.stFormSubmitButton > button[kind="primary"] {
        background: linear-gradient(90deg, #25F4EE 0%, #FE2C55 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        font-weight: bold !important;
        border-radius: 10px !important;
    }
    div.stButton > button, div.stFormSubmitButton > button[kind="secondary"] {
        background-color: #1F1F1F !important;
        color: #FFFFFF !important;
        border: 1px solid #444444 !important;
        border-radius: 10px !important;
    }
    details summary, div[data-testid="stExpander"] summary {
        background-color: #1A1A1A !important;
        color: #FFFFFF !important;
        border-radius: 10px !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"], div[data-testid="stForm"] {
        background-color: #121212 !important;
        border: 1px solid #333333 !important;
        border-radius: 16px !important;
        padding: 14px !important;
    }
    input, textarea, div[data-baseweb="input"], div[data-baseweb="textarea"], div[data-baseweb="select"] > div {
        background-color: #222222 !important;
        color: #FFFFFF !important;
        border: 1px solid #555555 !important;
    }
    section[data-testid="stFileUploaderDropzone"] {
        background-color: #1E1E1E !important;
        border: 2px dashed #25F4EE !important;
        border-radius: 12px !important;
    }
    header[data-testid="stHeader"] {
        background-color: rgba(0,0,0,0);
    }
</style>
""", unsafe_allow_html=True)

# --- 1. CONNECT TO SUPABASE ---
def init_supabase():
    url = "https://ywljisbwkcpryjuncnbe.supabase.co"
    key = "sb_publishable_KKAJHL2CYzhFXE2DbVCMww_WqgxJKfm"
    return create_client(url, key, options=ClientOptions(postgrest_client_timeout=15))

supabase = init_supabase()

if "logged_in_user" not in st.session_state:
    st.session_state.logged_in_user = None
if "active_page" not in st.session_state:
    st.session_state.active_page = "Home"
if "selected_hashtag" not in st.session_state:
    st.session_state.selected_hashtag = ""
if "draft_caption" not in st.session_state:
    st.session_state.draft_caption = ""

def send_notification(recipient, actor, message):
    if recipient != actor:
        supabase.table("notifications").insert({
            "recipient": recipient,
            "actor": actor,
            "message": message,
            "time": datetime.now().strftime("%I:%M %p"),
            "is_read": False
        }).execute()

# --- 2. LOGIN, SIGN-UP & PASSWORD RESET ---
if st.session_state.logged_in_user is None:
    st.markdown("<h1 style='text-align: center;'>🎵 SteveSocial 2.0</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #AAAAAA;'>Social Feed • Channels • Marketplace • Statuses • Voice Chat</p>", unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["🔑 Login", "✨ Create Account", "🔓 Reset Password"])

    with tab1:
        with st.form("login_form"):
            login_user = st.text_input("Username")
            login_pass = st.text_input("Password", type="password")
            if st.form_submit_button("Login", type="primary", use_container_width=True):
                clean_user = login_user.strip().lower()
                clean_pass = login_pass.strip()
                res = supabase.table("users").select("*").eq("username", clean_user).eq("password", clean_pass).execute()
                if len(res.data) > 0:
                    st.session_state.logged_in_user = clean_user
                    st.session_state.active_page = "Home"
                    st.rerun()
                else:
                    st.error("Wrong username or password.")

    with tab2:
        with st.form("signup_form"):
            new_user = st.text_input("Choose a Username")
            new_pass = st.text_input("Choose a Password", type="password")
            sec_q = st.selectbox("Security Question:", [
                "What is your favorite city?",
                "What is your favorite football team?",
                "What was your first school's name?"
            ])
            sec_a = st.text_input("Your Security Answer")
            if st.form_submit_button("Sign Up (+100 Free SteveCoins 🪙)", type="primary", use_container_width=True):
                clean_new = new_user.strip().lower()
                clean_new_pass = new_pass.strip()
                clean_ans = sec_a.strip().lower()
                if clean_new == "" or clean_new_pass == "" or clean_ans == "":
                    st.warning("Please fill in all fields.")
                else:
                    existing = supabase.table("users").select("*").eq("username", clean_new).execute()
                    if len(existing.data) > 0:
                        st.error("That username is already taken.")
                    else:
                        supabase.table("users").insert({
                            "username": clean_new,
                            "password": clean_new_pass,
                            "security_question": sec_q,
                            "security_answer": clean_ans,
                            "coins": 100
                        }).execute()
                        st.success("Account created with 100 SteveCoins! Switch to Login.")

    with tab3:
        st.subheader("🔓 Recover Your Account")
        reset_user = st.text_input("Enter your Username", key="reset_u").strip().lower()
        if reset_user:
            user_check = supabase.table("users").select("username, security_question, security_answer").eq("username", reset_user).execute().data
            if len(user_check) == 0:
                st.warning("Username not found.")
            else:
                q_text = user_check[0].get("security_question") or "What is your favorite city?"
                st.info(f"Security Question: **{q_text}**")
                with st.form("reset_pass_form"):
                    ans_input = st.text_input("Your Answer")
                    new_p = st.text_input("Enter New Password", type="password")
                    if st.form_submit_button("Update Password", type="primary", use_container_width=True):
                        saved_ans = (user_check[0].get("security_answer") or "").strip().lower()
                        if ans_input.strip().lower() == saved_ans and new_p.strip() != "":
                            supabase.table("users").update({"password": new_p.strip()}).eq("username", reset_user).execute()
                            st.success("Password updated! Switch to Login.")
                        else:
                            st.error("Incorrect answer or empty password.")

# --- 3. MAIN 6-TAB SUPER-APP ---
else:
    me = st.session_state.logged_in_user
    supabase.table("users").update({"last_seen": datetime.now(timezone.utc).isoformat()}).eq("username", me).execute()

    unread_msgs = len(supabase.table("messages").select("id").eq("receiver", me).eq("is_read", False).execute().data)
    unread_notifs = len(supabase.table("notifications").select("id").eq("recipient", me).eq("is_read", False).execute().data)
    total_unread = unread_msgs + unread_notifs
    inbox_label = f"💬 ({total_unread})" if total_unread > 0 else "💬 Inbox"

    nav_cols = st.columns(6)
    pages = [
        ("Home", "🏠 Home"),
        ("Explore", "🔍 Explore"),
        ("Hub", "🌐 Hub"),
        ("Create", "➕ Create"),
        ("Inbox", inbox_label),
        ("Me", "👤 Me"),
    ]
    for idx, (page_key, label) in enumerate(pages):
        btn_type = "primary" if st.session_state.active_page == page_key else "secondary"
        if nav_cols[idx].button(label, key=f"nav_{page_key}", type=btn_type, use_container_width=True):
            st.session_state.active_page = page_key
            st.rerun()

    st.divider()
    all_users_data = supabase.table("users").select("username, bio, avatar_url, security_question, saved_posts, pinned_post_id, is_private, is_verified, last_seen, coins, streak_days, last_claim_date").execute().data
    user_map = {u["username"]: u for u in all_users_data}
    all_usernames = list(user_map.keys())
    my_info = user_map.get(me, {})
    my_saved_ids = my_info.get("saved_posts") or []
    my_pinned_id = my_info.get("pinned_post_id")
    my_is_private = my_info.get("is_private") or False
    my_coins = my_info.get("coins") if my_info.get("coins") is not None else 100

    following_res = supabase.table("follows").select("following, status").eq("follower", me).execute().data
    my_following_list = [row["following"] for row in following_res if (row.get("status") or "accepted") == "accepted"]

    all_posts = supabase.table("posts").select("*").order("id", desc=True).execute().data

    all_tags = []
    for p in all_posts:
        found_tags = re.findall(r"#\w+", (p.get("text") or "").lower())
        all_tags.extend(found_tags)
    trending_tags = Counter(all_tags).most_common(6)

    def format_caption_with_hashtags(text):
        return re.sub(r"(#\w+)", r"<span style='color:#25F4EE; font-weight:bold;'>\1</span>", text)

    def get_user_badges(uname):
        u_obj = user_map.get(uname, {})
        badge = " ☑️" if u_obj.get("is_verified") else ""
        online_dot = ""
        if u_obj.get("last_seen"):
            try:
                last_dt = datetime.fromisoformat(u_obj["last_seen"].replace("Z", "+00:00"))
                if (datetime.now(timezone.utc) - last_dt).total_seconds() < 300:
                    online_dot = " 🟢"
            except Exception:
                pass
        return f"**@{uname}**{badge}{online_dot}"

    def get_post_score(post):
        return (
            (post.get("likes") or 0)
            + (post.get("fire_count") or 0)
            + (post.get("haha_count") or 0)
            + (post.get("clap_count") or 0)
            + (post.get("tips_received") or 0)
            + len(post.get("comments") or []) * 2
        )

    def render_post(post, prefix, is_pinned=False):
        post_id = post["id"]
        author = post["username"]
        author_info = user_map.get(author, {})
        avatar = author_info.get("avatar_url")

        with st.container(border=True):
            if is_pinned:
                st.caption("📌 **Pinned Highlight**")

            c_pic, c_name, c_act = st.columns([1, 4, 2])
            if avatar:
                c_pic.image(avatar, width=48)
            else:
                c_pic.markdown("## 👤")

            c_name.markdown(get_user_badges(author))
            tips_txt = f" • 🪙 {post.get('tips_received') or 0} tips" if (post.get("tips_received") or 0) > 0 else ""
            c_name.caption(f"🕒 {post['time']}{tips_txt}")

            if author == me:
                b_pin, b_del = c_act.columns(2)
                pin_icon = "📌" if my_pinned_id != post_id else "✖"
                if b_pin.button(pin_icon, key=f"{prefix}_pin_{post_id}", help="Pin/Unpin to Me tab", use_container_width=True):
                    new_pin = None if my_pinned_id == post_id else post_id
                    supabase.table("users").update({"pinned_post_id": new_pin}).eq("username", me).execute()
                    st.rerun()
                if b_del.button("🗑️", key=f"{prefix}_del_{post_id}", help="Delete post", use_container_width=True):
                    supabase.table("posts").delete().eq("id", post_id).execute()
                    st.rerun()
            else:
                if author in my_following_list:
                    if c_act.button("✓ Following", key=f"{prefix}_unfollow_{post_id}", use_container_width=True):
                        supabase.table("follows").delete().eq("follower", me).eq("following", author).execute()
                        st.rerun()
                else:
                    if c_act.button("+ Follow", key=f"{prefix}_follow_{post_id}", type="primary", use_container_width=True):
                        supabase.table("follows").insert({"follower": me, "following": author, "status": "accepted"}).execute()
                        send_notification(author, me, f"@{me} started following you!")
                        st.rerun()
            if post.get("repost_of_user"):
                st.info(f"🔄 **Reposted from @{post['repost_of_user']}:** {post.get('repost_of_text') or ''}")

            media_url = post.get("media_url")
            if media_url:
                if media_url.lower().endswith((".mp4", ".mov", ".webm")):
                    st.video(media_url)
                else:
                    st.image(media_url, use_container_width=True)

            if post.get("audio_url"):
                st.audio(post["audio_url"])

            if post["text"]:
                st.markdown(format_caption_with_hashtags(post["text"]), unsafe_allow_html=True)

            if post.get("poll_question") and post.get("poll_opt1") and post.get("poll_opt2"):
                st.markdown(f"📊 **Poll:** {post['poll_question']}")
                voters = post.get("poll_voters") or []
                v1 = post.get("poll_votes1") or 0
                v2 = post.get("poll_votes2") or 0
                total_v = v1 + v2

                if me in voters:
                    p1_pct = int((v1 / total_v) * 100) if total_v > 0 else 0
                    p2_pct = int((v2 / total_v) * 100) if total_v > 0 else 0
                    st.progress(p1_pct / 100, text=f"{post['poll_opt1']} — {p1_pct}% ({v1} votes)")
                    st.progress(p2_pct / 100, text=f"{post['poll_opt2']} — {p2_pct}% ({v2} votes)")
                else:
                    pc1, pc2 = st.columns(2)
                    if pc1.button(f"🗳️ {post['poll_opt1']}", key=f"v1_{prefix}_{post_id}", use_container_width=True):
                        supabase.table("posts").update({"poll_votes1": v1 + 1, "poll_voters": voters + [me]}).eq("id", post_id).execute()
                        send_notification(author, me, f"@{me} voted on your poll!")
                        st.rerun()
                    if pc2.button(f"🗳️ {post['poll_opt2']}", key=f"v2_{prefix}_{post_id}", use_container_width=True):
                        supabase.table("posts").update({"poll_votes2": v2 + 1, "poll_voters": voters + [me]}).eq("id", post_id).execute()
                        send_notification(author, me, f"@{me} voted on your poll!")
                        st.rerun()

            r1, r2, r3, r4, r5 = st.columns(5)
            if r1.button(f"❤️ {post.get('likes') or 0}", key=f"like_{prefix}_{post_id}", use_container_width=True):
                supabase.table("posts").update({"likes": (post.get("likes") or 0) + 1}).eq("id", post_id).execute()
                send_notification(author, me, f"@{me} loved ❤️ your post!")
                st.rerun()
            if r2.button(f"🔥 {post.get('fire_count') or 0}", key=f"fire_{prefix}_{post_id}", use_container_width=True):
                supabase.table("posts").update({"fire_count": (post.get("fire_count") or 0) + 1}).eq("id", post_id).execute()
                send_notification(author, me, f"@{me} reacted 🔥 to your post!")
                st.rerun()
            if r3.button(f"😂 {post.get('haha_count') or 0}", key=f"haha_{prefix}_{post_id}", use_container_width=True):
                supabase.table("posts").update({"haha_count": (post.get("haha_count") or 0) + 1}).eq("id", post_id).execute()
                send_notification(author, me, f"@{me} laughed 😂 at your post!")
                st.rerun()
            if r4.button(f"👏 {post.get('clap_count') or 0}", key=f"clap_{prefix}_{post_id}", use_container_width=True):
                supabase.table("posts").update({"clap_count": (post.get("clap_count") or 0) + 1}).eq("id", post_id).execute()
                send_notification(author, me, f"@{me} applauded 👏 your post!")
                st.rerun()

            is_saved = post_id in my_saved_ids
            save_label = "🔖 Saved" if is_saved else "🔖 Save"
            if r5.button(save_label, key=f"save_{prefix}_{post_id}", use_container_width=True):
                updated_saved = [i for i in my_saved_ids if i != post_id] if is_saved else my_saved_ids + [post_id]
                supabase.table("users").update({"saved_posts": updated_saved}).eq("username", me).execute()
                st.rerun()

            c_com, c_rep, c_tip = st.columns([2, 1, 1])
            post_comments = post.get("comments") or []
            with c_com.expander(f"💬 {len(post_comments)} Comments"):
                for comment in post_comments:
                    st.write(f"• {comment}")
                with st.form(f"comment_form_{prefix}_{post_id}", clear_on_submit=True):
                    reply = st.text_input("Write a comment...", placeholder="Add a comment...")
                    if st.form_submit_button("Post Comment", use_container_width=True):
                        if reply.strip():
                            updated = post_comments + [f"**@{me}**: {reply.strip()}"]
                            supabase.table("posts").update({"comments": updated}).eq("id", post_id).execute()
                            send_notification(author, me, f"@{me} commented: '{reply.strip()[:30]}'")
                            st.rerun()

            if author != me:
                if c_rep.button("🔄 Repost", key=f"repost_{prefix}_{post_id}", use_container_width=True):
                    supabase.table("posts").insert({
                        "username": me,
                        "time": datetime.now().strftime("%I:%M %p"),
                        "text": f"Sharing from @{author}! #SteveSocial",
                        "likes": 0, "fire_count": 0, "haha_count": 0, "clap_count": 0,
                        "comments": [],
                        "media_url": post.get("media_url"),
                        "audio_url": post.get("audio_url"),
                        "repost_of_user": author,
                        "repost_of_text": post.get("text") or ""
                    }).execute()
                    send_notification(author, me, f"@{me} reposted 🔄 your post!")
                    st.rerun()

                if c_tip.button("🎁 +10 🪙", key=f"tip_{prefix}_{post_id}", help="Tip 10 SteveCoins", use_container_width=True):
                    if my_coins >= 10:
                        author_coins = author_info.get("coins") if author_info.get("coins") is not None else 100
                        supabase.table("users").update({"coins": my_coins - 10}).eq("username", me).execute()
                        supabase.table("users").update({"coins": author_coins + 10}).eq("username", author).execute()
                        supabase.table("posts").update({"tips_received": (post.get("tips_received") or 0) + 10}).eq("id", post_id).execute()
                        send_notification(author, me, f"@{me} tipped you 🎁 10 SteveCoins!")
                        st.rerun()
                    else:
                        st.warning("Not enough SteveCoins!")
    page = st.session_state.active_page

    # --- 1. HOME (WHATSAPP STATUS + FEEDS) ---
    if page == "Home":
        cutoff_24h = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
        active_stories = supabase.table("stories").select("*").gte("created_at", cutoff_24h).order("id", desc=True).execute().data

        with st.expander(f"🟢 Status Updates ({len(active_stories)} active • 24h) — Tap to Post or Watch", expanded=True):
            st_tab_view, st_tab_add = st.tabs(["👀 Watch Statuses", "➕ Add My Status"])

            with st_tab_add:
                with st.form("story_form", clear_on_submit=True):
                    st_media = st.file_uploader("Upload Photo or Short Video Status (Optional)", type=["jpg", "jpeg", "png", "mp4", "mov"])
                    sc1, sc2 = st.columns([3, 1])
                    story_txt = sc1.text_input("Status Caption / Text", placeholder="Write a status update...")
                    story_bg = sc2.selectbox("Card Color", ["#FE2C55", "#25F4EE", "#00A884", "#7B2CBF", "#FF9F1C"])
                    if st.form_submit_button("🟢 Share Status (24h)", type="primary", use_container_width=True):
                        if story_txt.strip() or st_media is not None:
                            st_url = None
                            if st_media is not None:
                                ext = st_media.name.split(".")[-1]
                                s_fname = f"status_{me}_{int(time.time())}.{ext}"
                                supabase.storage.from_("media").upload(s_fname, st_media.read(), {"content-type": st_media.type})
                                st_url = supabase.storage.from_("media").get_public_url(s_fname)
                            supabase.table("stories").insert({
                                "username": me, "text": story_txt.strip(), "bg_color": story_bg,
                                "media_url": st_url, "viewers": []
                            }).execute()
                            st.rerun()
                        else:
                            st.warning("Add a photo, video, or text for your status.")

            with st_tab_view:
                if len(active_stories) == 0:
                    st.caption("No active statuses right now—switch to **➕ Add My Status** to share yours!")
                else:
                    status_options = [f"@{s['username']} ({s['id']})" for s in active_stories]
                    selected_label = st.radio("Tap a creator's status to view:", status_options, horizontal=True, label_visibility="collapsed")
                    sel_idx = status_options.index(selected_label)
                    current_st = active_stories[sel_idx]
                    st_id = current_st["id"]
                    st_owner = current_st["username"]
                    viewers_list = current_st.get("viewers") or []

                    if st_owner != me and me not in viewers_list:
                        viewers_list = viewers_list + [me]
                        supabase.table("stories").update({"viewers": viewers_list}).eq("id", st_id).execute()

                    with st.container(border=True):
                        sh1, sh2 = st.columns([4, 1])
                        sh1.markdown(f"**🟢 @{st_owner}'s Status** • 👁️ {len(viewers_list)} views")
                        if st_owner == me:
                            if sh2.button("🗑️", key=f"del_st_{st_id}", help="Delete status", use_container_width=True):
                                supabase.table("stories").delete().eq("id", st_id).execute()
                                st.rerun()

                        if current_st.get("media_url"):
                            if current_st["media_url"].lower().endswith((".mp4", ".mov", ".webm")):
                                st.video(current_st["media_url"])
                            else:
                                st.image(current_st["media_url"], use_container_width=True)

                        if current_st.get("text"):
                            st.markdown(
                                f"<div style='background:{current_st['bg_color']}; padding:16px; border-radius:12px; text-align:center; color:#FFF; font-size:18px; margin-top:6px;'>"
                                f"{current_st['text']}</div>",
                                unsafe_allow_html=True
                            )

                        if st_owner == me:
                            with st.expander(f"👁️ Viewed by {len(viewers_list)} people"):
                                if len(viewers_list) == 0:
                                    st.caption("No views yet.")
                                else:
                                    for v in viewers_list:
                                        st.write(f"• @{v}")
                        else:
                            with st.form(f"reply_st_{st_id}", clear_on_submit=True):
                                st_reply = st.text_input("Reply to status...", label_visibility="collapsed", placeholder=f"Reply privately to @{st_owner}'s status...")
                                if st.form_submit_button("Send Status Reply 💬", use_container_width=True):
                                    if st_reply.strip():
                                        supabase.table("messages").insert({
                                            "sender": me, "receiver": st_owner,
                                            "text": f"🟢 *Replied to your status*: {st_reply.strip()}",
                                            "time": datetime.now().strftime("%I:%M %p"), "is_read": False
                                        }).execute()
                                        st.success(f"Reply sent to @{st_owner}'s Inbox!")

        feed_choice = st.radio("Feed Filter", ["🔥 For You", "👥 Following", "🏆 Top Ranked"], horizontal=True, label_visibility="collapsed")

        if feed_choice == "🔥 For You":
            for post in all_posts:
                render_post(post, "foryou")
        elif feed_choice == "👥 Following":
            followed_posts = [p for p in all_posts if p["username"] in my_following_list]
            if len(followed_posts) == 0:
                st.info("You aren't following anyone with posts yet—tap **+ Follow** on creators in **🔥 For You** or **🔍 Explore**!")
            else:
                for post in followed_posts:
                    render_post(post, "following")
        elif feed_choice == "🏆 Top Ranked":
            ranked_posts = sorted(all_posts, key=get_post_score, reverse=True)
            for post in ranked_posts:
                render_post(post, "ranked")
    # --- 2. EXPLORE (LEADERBOARD + GALLERY + HASHTAGS) ---
    elif page == "Explore":
        st.subheader("🔍 Explore & Discover")

        st.markdown("#### 🏆 Top Creators Leaderboard")
        ranked_creators = sorted(
            all_users_data,
            key=lambda u: sum(get_post_score(p) for p in all_posts if p["username"] == u["username"]),
            reverse=True
        )[:3]
        if ranked_creators:
            l_cols = st.columns(len(ranked_creators))
            medals = ["🥇", "🥈", "🥉"]
            for i, rc in enumerate(ranked_creators):
                score_val = sum(get_post_score(p) for p in all_posts if p["username"] == rc["username"])
                v_mark = " ☑️" if rc.get("is_verified") else ""
                l_cols[i].metric(f"{medals[i]} @{rc['username']}{v_mark}", f"{score_val} pts")

        if trending_tags:
            st.markdown("#### 🔥 Trending Hashtags")
            tag_cols = st.columns(len(trending_tags))
            for i, (tag, count) in enumerate(trending_tags):
                if tag_cols[i].button(f"{tag} ({count})", key=f"tag_btn_{tag}", use_container_width=True):
                    st.session_state.selected_hashtag = tag
                    st.rerun()

        query = st.text_input("Search by #hashtag, username, or keyword", value=st.session_state.selected_hashtag)
        if st.session_state.selected_hashtag and st.button("✖ Clear Hashtag Filter"):
            st.session_state.selected_hashtag = ""
            st.rerun()

        if query.strip():
            st.markdown(f"#### 📝 Results for `{query}`")
            matched_posts = [p for p in all_posts if query.lower() in (p.get("text") or "").lower() or query.lower() in p["username"].lower()]
            for post in matched_posts:
                render_post(post, "explore")
        else:
            media_posts = [p for p in all_posts if p.get("media_url")]
            if media_posts:
                st.markdown("#### 📸 Visual Discovery Gallery")
                g_cols = st.columns(2)
                for idx, mp in enumerate(media_posts[:6]):
                    with g_cols[idx % 2]:
                        with st.container(border=True):
                            st.caption(f"**@{mp['username']}** • ❤️ {mp.get('likes') or 0}")
                            if mp["media_url"].lower().endswith((".mp4", ".mov", ".webm")):
                                st.video(mp["media_url"])
                            else:
                                st.image(mp["media_url"], use_container_width=True)
                            if mp.get("text"):
                                st.caption(mp["text"][:60])

        st.markdown("#### 🌟 Creator Spotlight")
        matched_users = [u for u in all_users_data if query.lower() in u["username"].lower() or query.lower() in (u.get("bio") or "").lower()]
        for u in matched_users:
            uname = u["username"]
            with st.container(border=True):
                uc1, uc2, uc3 = st.columns([1, 4, 2])
                if u.get("avatar_url"):
                    uc1.image(u["avatar_url"], width=55)
                else:
                    uc1.markdown("# 👤")
                uc2.markdown(get_user_badges(uname))
                uc2.caption(u.get("bio") or "Hey there! I am on SteveSocial 🎵")
                if uname != me:
                    if uname in my_following_list:
                        if uc3.button("✓ Following", key=f"exp_unf_{uname}", use_container_width=True):
                            supabase.table("follows").delete().eq("follower", me).eq("following", uname).execute()
                            st.rerun()
                    else:
                        if uc3.button("+ Follow", key=f"exp_fol_{uname}", type="primary", use_container_width=True):
                            supabase.table("follows").insert({"follower": me, "following": uname, "status": "accepted"}).execute()
                            send_notification(uname, me, f"@{me} started following you!")
                            st.rerun()

    # --- 3. COMMUNITY HUB (TELEGRAM CHANNELS + FACEBOOK MARKETPLACE) ---
    elif page == "Hub":
        hub_tab1, hub_tab2 = st.tabs(["📢 Telegram Channels", "🛍️ Local Marketplace"])

        with hub_tab1:
            st.subheader("📢 Community Channels & Group Rooms")
            with st.expander("➕ Create a New Channel"):
                with st.form("new_channel_form", clear_on_submit=True):
                    ch_name = st.text_input("Channel Name", placeholder="e.g., Mwanza Tech & Coding")
                    ch_desc = st.text_input("Description", placeholder="What is this channel about?")
                    if st.form_submit_button("Launch Channel 🚀", type="primary", use_container_width=True):
                        if ch_name.strip():
                            supabase.table("channels").insert({
                                "name": ch_name.strip(), "description": ch_desc.strip(),
                                "owner": me, "members": [me]
                            }).execute()
                            st.rerun()

            all_channels = supabase.table("channels").select("*").order("id", desc=True).execute().data
            if len(all_channels) == 0:
                st.info("No channels yet—create the first community channel above!")
            else:
                ch_names = [f"#{c['name']} ({len(c.get('members') or [])} members)" for c in all_channels]
                sel_ch_label = st.selectbox("Select a Channel to Enter:", ch_names)
                sel_ch = all_channels[ch_names.index(sel_ch_label)]
                ch_id = sel_ch["id"]
                ch_members = sel_ch.get("members") or []

                with st.container(border=True):
                    cc1, cc2 = st.columns([4, 1])
                    cc1.markdown(f"### 📢 {sel_ch['name']}")
                    cc1.caption(f"{sel_ch.get('description') or ''} • Created by @{sel_ch['owner']}")
                    if me not in ch_members:
                        if cc2.button("Join +", key=f"join_ch_{ch_id}", type="primary", use_container_width=True):
                            supabase.table("channels").update({"members": ch_members + [me]}).eq("id", ch_id).execute()
                            st.rerun()

                    ch_msgs = supabase.table("channel_messages").select("*").eq("channel_id", ch_id).order("id", desc=False).limit(30).execute().data
                    for cm in ch_msgs:
                        st.markdown(f"**@{cm['sender']}** <small style='color:#AAA;'>({cm['time']})</small>: {cm['text']}", unsafe_allow_html=True)

                    with st.form(f"ch_msg_form_{ch_id}", clear_on_submit=True):
                        cm_txt = st.text_input("Broadcast message...", label_visibility="collapsed", placeholder=f"Send message to #{sel_ch['name']}...")
                        if st.form_submit_button("Send to Channel 📢", type="primary", use_container_width=True):
                            if cm_txt.strip():
                                supabase.table("channel_messages").insert({
                                    "channel_id": ch_id, "sender": me,
                                    "text": cm_txt.strip(), "time": datetime.now().strftime("%I:%M %p")
                                }).execute()
                                st.rerun()

        with hub_tab2:
            st.subheader("🛍️ SteveSocial Marketplace")
            with st.expander("➕ List an Item for Sale"):
                with st.form("market_form", clear_on_submit=True):
                    m_title = st.text_input("Item Name", placeholder="e.g., iPhone 13 Pro / Laptop / Sneakers")
                    mc1, mc2 = st.columns(2)
                    m_price = mc1.text_input("Price (TZS)", placeholder="e.g., TZS 450,000")
                    m_loc = mc2.text_input("Location", value="Mwanza, Tanzania")
                    m_desc = st.text_area("Details", placeholder="Condition, contact info, delivery options...")
                    m_img = st.file_uploader("Upload Item Photo (JPG/PNG)", type=["jpg", "jpeg", "png"])
                    if st.form_submit_button("Publish Listing 🏷️", type="primary", use_container_width=True):
                        if m_title.strip() and m_price.strip():
                            m_url = None
                            if m_img is not None:
                                m_ext = m_img.name.split(".")[-1]
                                m_fname = f"market_{me}_{int(time.time())}.{m_ext}"
                                supabase.storage.from_("media").upload(m_fname, m_img.read(), {"content-type": m_img.type})
                                m_url = supabase.storage.from_("media").get_public_url(m_fname)
                            supabase.table("market_items").insert({
                                "seller": me, "title": m_title.strip(), "price": m_price.strip(),
                                "location": m_loc.strip(), "description": m_desc.strip(),
                                "image_url": m_url, "created_at": datetime.now().strftime("%b %d")
                            }).execute()
                            st.rerun()

            items = supabase.table("market_items").select("*").order("id", desc=True).execute().data
            if len(items) == 0:
                st.info("No items listed yet—post the first item for sale above!")
            else:
                for it in items:
                    with st.container(border=True):
                        ic1, ic2 = st.columns([2, 3])
                        if it.get("image_url"):
                            ic1.image(it["image_url"], use_container_width=True)
                        else:
                            ic1.markdown("# 🛍️")
                        ic2.markdown(f"### {it['title']} • `{it['price']}`")
    # --- 4. CREATE POST, AUDIO VOICE NOTE OR POLL ---
    elif page == "Create":
        st.subheader("➕ Create a New Post, Audio Note or Poll")

        if st.button("✨ Generate Smart Caption & Hashtags", use_container_width=True):
            ideas = [
                "Habari zenu wadau! Leo tuko vibe gani? 🔥 #SteveSocial #Tanzania #Mwanza",
                "Focus on your goals and never give up! 💪🚀 #Motivation #SteveSocial",
                "Weekend vibes loading... drop your favorite song below! 🎶 #Music #Vibes",
                "Usikose kupiga kura kwenye poll yangu ya leo! 👇⚽ #Football #SteveSocial"
            ]
            st.session_state.draft_caption = random.choice(ideas)
            st.rerun()

        with st.form("create_post_form", clear_on_submit=True):
            uploaded_file = st.file_uploader("1. Photo (JPG/PNG) or Video (MP4 under 50MB)", type=["mp4", "mov", "jpg", "jpeg", "png"])
            uploaded_audio = st.file_uploader("2. Optional: Voice Note or Audio Track (MP3/WAV/M4A)", type=["mp3", "wav", "m4a", "ogg"])
            caption = st.text_area("3. Caption (use #hashtags!)", value=st.session_state.draft_caption, placeholder="What's happening? #SteveSocial #Mwanza")
            st.markdown("**4. Optional: Add an Interactive Poll**")
            poll_q = st.text_input("Poll Question (leave blank for normal post)", placeholder="e.g., Simba or Yanga?")
            pc1, pc2 = st.columns(2)
            opt1 = pc1.text_input("Option 1", placeholder="e.g., Simba SC")
            opt2 = pc2.text_input("Option 2", placeholder="e.g., Yanga SC")

            if st.form_submit_button("🚀 Publish Post", type="primary", use_container_width=True):
                if caption.strip() or uploaded_file is not None or uploaded_audio is not None or poll_q.strip():
                    media_public_url = None
                    if uploaded_file is not None:
                        file_ext = uploaded_file.name.split(".")[-1]
                        file_name = f"{me}_{int(time.time())}.{file_ext}"
                        supabase.storage.from_("media").upload(file_name, uploaded_file.read(), {"content-type": uploaded_file.type})
                        media_public_url = supabase.storage.from_("media").get_public_url(file_name)

                    audio_public_url = None
                    if uploaded_audio is not None:
                        a_ext = uploaded_audio.name.split(".")[-1]
                        a_name = f"audio_{me}_{int(time.time())}.{a_ext}"
                        supabase.storage.from_("media").upload(a_name, uploaded_audio.read(), {"content-type": uploaded_audio.type})
                        audio_public_url = supabase.storage.from_("media").get_public_url(a_name)

                    supabase.table("posts").insert({
                        "username": me, "time": datetime.now().strftime("%I:%M %p"),
                        "text": caption.strip(), "likes": 0, "fire_count": 0, "haha_count": 0, "clap_count": 0,
                        "comments": [], "media_url": media_public_url, "audio_url": audio_public_url,
                        "poll_question": poll_q.strip() or None, "poll_opt1": opt1.strip() or None, "poll_opt2": opt2.strip() or None
                    }).execute()
                    st.session_state.draft_caption = ""
                    st.session_state.active_page = "Home"
                    st.rerun()
                else:
                    st.warning("Please add a caption, media, audio, or a poll.")
    # --- 5. UNIFIED INBOX (VOICE-ENABLED DMS + ACTIVITY ALERTS) ---
    elif page == "Inbox":
        inbox_mode = st.radio("Inbox View", [f"💬 Direct Messages ({unread_msgs})", f"🔔 Activity Alerts ({unread_notifs})"], horizontal=True, label_visibility="collapsed")

        if "Direct Messages" in inbox_mode:
            st.subheader("💬 Direct Messages")
            other_users = [u for u in all_usernames if u != me]
            if len(other_users) == 0:
                st.info("No other users yet—share your link so friends can join!")
            else:
                chat_partner = st.selectbox("Choose who to chat with:", other_users, format_func=lambda x: f"@{x}")
                supabase.table("messages").update({"is_read": True}).eq("sender", chat_partner).eq("receiver", me).eq("is_read", False).execute()

                msgs_res = supabase.table("messages").select("*").or_(
                    f"and(sender.eq.{me},receiver.eq.{chat_partner}),and(sender.eq.{chat_partner},receiver.eq.{me})"
                ).order("id", desc=False).execute().data

                with st.container(border=True):
                    if len(msgs_res) == 0:
                        st.caption(f"No messages with @{chat_partner} yet. Say hi below! 👋")
                    else:
                        for m in msgs_res:
                            if m["sender"] == me:
                                seen_mark = "✓✓" if m.get("is_read") else "✓"
                                st.markdown(f"<div style='text-align: right; background: #262626; padding: 10px; border-radius: 12px; margin: 6px 0;'><b>You</b> <small style='color:#AAA;'>({m['time']} {seen_mark})</small><br>{m['text']}</div>", unsafe_allow_html=True)
                            else:
                                st.markdown(f"<div style='text-align: left; background: #1A1A2E; padding: 10px; border-radius: 12px; margin: 6px 0;'><b>@{m['sender']}</b> <small style='color:#AAA;'>({m['time']})</small><br>{m['text']}</div>", unsafe_allow_html=True)
                            if m.get("audio_url"):
                                st.audio(m["audio_url"])

                with st.form("dm_form", clear_on_submit=True):
                    dm_text = st.text_input("Type your message:", placeholder=f"Message @{chat_partner}...")
                    dm_audio = st.file_uploader("🎙️ Attach Voice Note (Optional)", type=["mp3", "wav", "m4a", "ogg"])
                    c_send, c_ref = st.columns([3, 1])
                    if c_send.form_submit_button("Send Message 💬", type="primary", use_container_width=True):
                        if dm_text.strip() or dm_audio is not None:
                            dm_audio_url = None
                            if dm_audio is not None:
                                da_ext = dm_audio.name.split(".")[-1]
                                da_name = f"dm_{me}_{int(time.time())}.{da_ext}"
                                supabase.storage.from_("media").upload(da_name, dm_audio.read(), {"content-type": dm_audio.type})
                                dm_audio_url = supabase.storage.from_("media").get_public_url(da_name)
                            supabase.table("messages").insert({
                                "sender": me, "receiver": chat_partner,
                                "text": dm_text.strip() or "🎙️ Voice Note",
                                "time": datetime.now().strftime("%I:%M %p"),
                                "is_read": False, "audio_url": dm_audio_url
                            }).execute()
                            st.rerun()
                    if c_ref.form_submit_button("🔄 Refresh", use_container_width=True):
                        st.rerun()
        else:
            st.subheader("🔔 Activity & Alerts")
            supabase.table("notifications").update({"is_read": True}).eq("recipient", me).eq("is_read", False).execute()
            my_notifs = supabase.table("notifications").select("*").eq("recipient", me).order("id", desc=True).limit(25).execute().data
            if len(my_notifs) == 0:
                st.info("No alerts yet—when people react, tip coins, repost, vote, or follow you, it appears here!")
            else:
                for n in my_notifs:
                    with st.container(border=True):
                        st.markdown(f"**{n['message']}** • <small style='color:#AAA;'>{n['time']}</small>", unsafe_allow_html=True)
    # --- 6. ME (WALLET, STREAK, CREATOR HUB, CONNECTIONS & SETTINGS) ---
    elif page == "Me":
        p_col1, p_col2 = st.columns([1, 3])
        if my_info.get("avatar_url"):
            p_col1.image(my_info["avatar_url"], width=90)
        else:
            p_col1.markdown("# 👤")
        privacy_badge = "🔒 Private" if my_is_private else "🌍 Public"
        v_badge = " ☑️" if my_info.get("is_verified") else ""
        p_col2.markdown(f"## @{me}{v_badge} • `{privacy_badge}`")
        p_col2.write(my_info.get("bio") or "Hey there! I am on SteveSocial 🎵")

        today_str = datetime.now().strftime("%Y-%m-%d")
        streak_val = my_info.get("streak_days") or 1
        w1, w2, w3 = st.columns([2, 2, 2])
        w1.metric("🪙 SteveCoins", my_coins)
        w2.metric("🔥 Daily Streak", f"{streak_val} days")
        if my_info.get("last_claim_date") != today_str:
            if w3.button("🎁 Claim +20 🪙", type="primary", use_container_width=True):
                supabase.table("users").update({
                    "coins": my_coins + 20, "streak_days": streak_val + 1, "last_claim_date": today_str
                }).eq("username", me).execute()
                st.rerun()
        else:
            w3.button("✅ Claimed Today", disabled=True, use_container_width=True)

        my_posts = [p for p in all_posts if p["username"] == me]
        total_reactions = sum((p.get("likes") or 0) + (p.get("fire_count") or 0) + (p.get("haha_count") or 0) + (p.get("clap_count") or 0) for p in my_posts)

        followers_data = supabase.table("follows").select("follower, status").eq("following", me).execute().data
        my_followers_list = [row["follower"] for row in followers_data if (row.get("status") or "accepted") == "accepted"]
        pending_requests = [row["follower"] for row in followers_data if row.get("status") == "pending"]

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Followers", len(my_followers_list))
        m2.metric("Following", len(my_following_list))
        m3.metric("Posts", len(my_posts))
        m4.metric("Reactions", total_reactions)

        if my_pinned_id:
            pinned_list = [p for p in my_posts if p["id"] == my_pinned_id]
            if pinned_list:
                render_post(pinned_list[0], "pinned", is_pinned=True)

        conn_label = f"👥 Connections ({len(pending_requests)} req)" if pending_requests else "👥 Connections"
        me_tab = st.radio("My Space", ["📝 My Posts", conn_label, f"🔖 Saved ({len(my_saved_ids)})", "⚙️ Edit Profile"], horizontal=True, label_visibility="collapsed")

        if me_tab == "📝 My Posts":
            if len(my_posts) == 0:
                st.info("You haven't posted yet—tap **➕ Create** to share your first post!")
            else:
                for post in my_posts:
                    render_post(post, "myposts")

        elif "Connections" in me_tab:
            if pending_requests:
                st.markdown("#### ⏳ Pending Follow Requests")
                for req_user in pending_requests:
                    with st.container(border=True):
                        rc1, rc2, rc3 = st.columns([3, 1, 1])
                        rc1.markdown(f"**@{req_user}** wants to follow you")
                        if rc2.button("✅ Approve", key=f"app_{req_user}", type="primary", use_container_width=True):
                            supabase.table("follows").update({"status": "accepted"}).eq("follower", req_user).eq("following", me).execute()
                            send_notification(req_user, me, f"@{me} approved your follow request!")
                            st.rerun()
                        if rc3.button("❌ Decline", key=f"dec_{req_user}", use_container_width=True):
                            supabase.table("follows").delete().eq("follower", req_user).eq("following", me).execute()
                            st.rerun()

            st.markdown(f"#### 👥 Your Followers ({len(my_followers_list)})")
            if len(my_followers_list) == 0:
                st.caption("No followers yet.")
            else:
                for f_user in my_followers_list:
                    with st.container(border=True):
                        fc1, fc2, fc3 = st.columns([3, 2, 2])
                        fc1.markdown(get_user_badges(f_user))
                        if f_user not in my_following_list:
                            if fc2.button("+ Follow Back", key=f"fb_{f_user}", type="primary", use_container_width=True):
                                supabase.table("follows").insert({"follower": me, "following": f_user, "status": "accepted"}).execute()
                                send_notification(f_user, me, f"@{me} followed you back!")
                                st.rerun()
                        else:
                            fc2.caption("✓ Mutual")
                        if fc3.button("✖ Remove", key=f"rem_{f_user}", use_container_width=True):
                            supabase.table("follows").delete().eq("follower", f_user).eq("following", me).execute()
                            st.rerun()

            st.markdown(f"#### ➡️ People You Follow ({len(my_following_list)})")
            if len(my_following_list) == 0:
                st.caption("You aren't following anyone yet.")
            else:
                for fg_user in my_following_list:
                    with st.container(border=True):
                        gc1, gc2 = st.columns([4, 2])
                        gc1.markdown(get_user_badges(fg_user))
                        if gc2.button("Unfollow", key=f"unf_me_{fg_user}", use_container_width=True):
                            supabase.table("follows").delete().eq("follower", me).eq("following", fg_user).execute()
                            st.rerun()

        elif "Saved" in me_tab:
            saved_posts = [p for p in all_posts if p["id"] in my_saved_ids]
            if len(saved_posts) == 0:
                st.info("No saved posts yet—tap **🔖 Save** on any post to bookmark it here!")
            else:
                for post in saved_posts:
                    render_post(post, "saved")

        else:
            with st.form("edit_profile_form"):
                new_avatar = st.file_uploader("Upload Profile Picture (JPG/PNG)", type=["jpg", "jpeg", "png"])
                new_bio = st.text_input("Your Bio", value=my_info.get("bio") or "")
                new_private = st.toggle("🔒 Private Account (Require approval for new followers)", value=my_is_private)
                new_sec_q = st.selectbox("Security Question", [
                    "What is your favorite city?",
                    "What is your favorite football team?",
                    "What was your first school's name?"
                ])
                new_sec_a = st.text_input("New Security Answer (leave blank to keep current)")
                if st.form_submit_button("Save Profile", type="primary", use_container_width=True):
                    update_data = {"bio": new_bio.strip(), "is_private": new_private, "security_question": new_sec_q}
                    if new_sec_a.strip():
                        update_data["security_answer"] = new_sec_a.strip().lower()
                    if new_avatar is not None:
                        ext = new_avatar.name.split(".")[-1]
                        avatar_filename = f"avatar_{me}_{int(time.time())}.{ext}"
                        supabase.storage.from_("media").upload(avatar_filename, new_avatar.read(), {"content-type": new_avatar.type})
                        update_data["avatar_url"] = supabase.storage.from_("media").get_public_url(avatar_filename)
                    supabase.table("users").update(update_data).eq("username", me).execute()
                    st.success("Profile updated!")
                    st.rerun()

        st.divider()
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.logged_in_user = None
            st.rerun()

st.divider()
st.caption("Created by **Steve Ngowi** 🇹🇿")
