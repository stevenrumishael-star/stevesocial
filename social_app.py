import streamlit as st
import streamlit.components.v1 as components
from supabase import create_client, ClientOptions
from datetime import datetime, timezone, timedelta
import time
import re
import random
import hashlib
import qrcode
from io import BytesIO

from collections import Counter
from deep_translator import GoogleTranslator
st.set_page_config(page_title="SteveSocial 3.0", page_icon="🎵", layout="centered")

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
    div.stButton > button, div.stFormSubmitButton > button[kind="secondary"], button[kind="tertiary"] {
        background-color: #1F1F1F !important;
        color: #FFFFFF !important;
        border: 1px solid #444444 !important;
        border-radius: 10px !important;
    }
    div[data-baseweb="popover"] ul,
    div[data-baseweb="menu"],
    li[role="option"] {
        background-color: #161922 !important;
        color: #ffffff !important;
    }
    li[role="option"]:hover {
        background-color: #2b193d !important;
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

# --- 1. CONNECT TO SUPABASE & SECURITY HELPERS ---
def init_supabase():
    url = "https://ywljisbwkcpryjuncnbe.supabase.co"
    key = "sb_publishable_KKAJHL2CYzhFXE2DbVCMww_WqgxJKfm"
    return create_client(url, key, options=ClientOptions(postgrest_client_timeout=15))

supabase = init_supabase()

def hash_secret(secret_text):
    return hashlib.sha256(secret_text.strip().encode("utf-8")).hexdigest()

def verify_password(entered_pass, stored_pass):
    return entered_pass == stored_pass or hash_secret(entered_pass) == stored_pass

if "logged_in_user" not in st.session_state:
    st.session_state.logged_in_user = None
if "pending_pin_user" not in st.session_state:
    st.session_state.pending_pin_user = None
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

# --- 2. SECURE LOGIN (WITH 2-STEP PIN), SIGN-UP & RECOVERY ---
if st.session_state.logged_in_user is None:
    st.markdown("<h1 style='text-align: center;'>🎵 SteveSocial 3.0</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #AAAAAA;'>Encrypted Auth • VIP Economy • Trivia • Channels • Marketplace</p>", unsafe_allow_html=True)

    if st.session_state.pending_pin_user is not None:
        p_user = st.session_state.pending_pin_user
        st.info(f"🔐 Two-Step Verification is active for **@{p_user}**")
        with st.form("pin_verify_form"):
            pin_try = st.text_input("Enter your 4-Digit Security PIN", type="password", max_chars=4)
            c_p1, c_p2 = st.columns(2)
            if c_p1.form_submit_button("Verify PIN 🔓", type="primary", use_container_width=True):
                u_row = supabase.table("users").select("login_pin").eq("username", p_user).execute().data[0]
                if verify_password(pin_try, u_row.get("login_pin") or ""):
                    st.session_state.logged_in_user = p_user
                    st.session_state.pending_pin_user = None
                    st.session_state.active_page = "Home"
                    st.rerun()
                else:
                    st.error("Incorrect 4-Digit PIN.")
            if c_p2.form_submit_button("Cancel", use_container_width=True):
                st.session_state.pending_pin_user = None
                st.rerun()
    else:
        tab1, tab2, tab3 = st.tabs(["🔑 Login", "✨ Create Account", "🔓 Reset Password"])

        with tab1:
            with st.form("login_form"):
                login_user = st.text_input("Username")
                login_pass = st.text_input("Password", type="password")
                if st.form_submit_button("Login", type="primary", use_container_width=True):
                    clean_user = login_user.strip().lower()
                    clean_pass = login_pass.strip()
                    res = supabase.table("users").select("*").eq("username", clean_user).execute().data
                    if len(res) > 0 and verify_password(clean_pass, res[0]["password"]):
                        if res[0]["password"] == clean_pass:
                            supabase.table("users").update({"password": hash_secret(clean_pass)}).eq("username", clean_user).execute()
                        if res[0].get("login_pin"):
                            st.session_state.pending_pin_user = clean_user
                            st.rerun()
                        else:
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
                        existing = supabase.table("users").select("username").eq("username", clean_new).execute().data
                        if len(existing) > 0:
                            st.error("That username is already taken.")
                        else:
                            supabase.table("users").insert({
                                "username": clean_new,
                                "password": hash_secret(clean_new_pass),
                                "security_question": sec_q,
                                "security_answer": hash_secret(clean_ans),
                                "coins": 100
                            }).execute()
                            ref_by = st.query_params.get("ref", "").strip().lower()
                            if ref_by and ref_by != clean_new:
                                ref_user = supabase.table("users").select("coins").eq("username", ref_by).execute().data
                                if ref_user:
                                    supabase.table("users").update({"coins": (ref_user[0].get("coins") or 100) + 30}).eq("username", ref_by).execute()
                                    supabase.table("users").update({"coins": 130}).eq("username", clean_new).execute()
                                    send_notification(ref_by, clean_new, f"📲 @{clean_new} joined via your QR Invite! You earned +30 🪙!")
         
                            st.success("Encrypted account created with 100 SteveCoins! Switch to Login.")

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
                            saved_ans = (user_check[0].get("security_answer") or "").strip()
                            if verify_password(ans_input.strip().lower(), saved_ans) and new_p.strip() != "":
                                supabase.table("users").update({"password": hash_secret(new_p.strip())}).eq("username", reset_user).execute()
                                st.success("Password updated & encrypted! Switch to Login.")
                            else:
                                st.error("Incorrect answer or empty password.")
# --- 3. MAIN SUPER-APP INTERFACE ---
else:
    me = st.session_state.logged_in_user
    supabase.table("users").update({"last_seen": datetime.now(timezone.utc).isoformat()}).eq("username", me).execute()

    unread_msgs = len(supabase.table("messages").select("id").eq("receiver", me).eq("is_read", False).execute().data)
    unread_notifs = len(supabase.table("notifications").select("id").eq("recipient", me).eq("is_read", False).execute().data)
    total_unread = unread_msgs + unread_notifs
    inbox_label = f"💬 ({total_unread})" if total_unread > 0 else "💬 Inbox"

    pages = [
        ("Home", "🏠 Home"),
        ("Explore", "🔍 Explore"),
        ("Hub", "🌐 Hub"),
        ("Create", "➕ Create"),
        ("Inbox", inbox_label),
        ("Me", "👤 Me"),
    ]
    if me == "steve":
        pages.append(("Admin", "🛡️ Admin"))

    nav_cols = st.columns(len(pages))
    for idx, (page_key, label) in enumerate(pages):
        btn_type = "primary" if st.session_state.active_page == page_key else "secondary"
        if nav_cols[idx].button(label, key=f"nav_{page_key}", type=btn_type, use_container_width=True):
            st.session_state.active_page = page_key
            st.rerun()

    latest_ann = supabase.table("announcements").select("*").order("id", desc=True).limit(1).execute().data
    if latest_ann:
        st.info(f"📣 **Founder Broadcast:** {latest_ann[0]['message']} *({latest_ann[0].get('created_at') or ''})*")

    st.divider()

    all_users_data = supabase.table("users").select("username, bio, avatar_url, security_question, saved_posts, pinned_post_id, is_private, is_verified, last_seen, coins, streak_days, last_claim_date, blocked_users, profile_theme, login_pin").execute().data
    user_map = {u["username"]: u for u in all_users_data}
    all_usernames = list(user_map.keys())
    my_info = user_map.get(me, {})
    my_saved_ids = my_info.get("saved_posts") or []
    my_pinned_id = my_info.get("pinned_post_id")
    my_is_private = my_info.get("is_private") or False
    my_coins = my_info.get("coins") if my_info.get("coins") is not None else 100
    my_blocked = my_info.get("blocked_users") or []
    my_theme = my_info.get("profile_theme") or "default"

    following_res = supabase.table("follows").select("following, status").eq("follower", me).execute().data
    my_following_list = [row["following"] for row in following_res if (row.get("status") or "accepted") == "accepted"]

    raw_posts = supabase.table("posts").select("*").order("id", desc=True).execute().data
    visible_posts = [p for p in raw_posts if p["username"] not in my_blocked]
    all_posts = sorted(visible_posts, key=lambda x: (1 if x.get("is_boosted") else 0, x["id"]), reverse=True)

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
        crown = " 👑" if u_obj.get("profile_theme") == "gold" else ""
        online_dot = ""
        if u_obj.get("last_seen"):
            try:
                last_dt = datetime.fromisoformat(u_obj["last_seen"].replace("Z", "+00:00"))
                if (datetime.now(timezone.utc) - last_dt).total_seconds() < 300:
                    online_dot = " 🟢"
            except Exception:
                pass
        return f"**@{uname}**{badge}{crown}{online_dot}"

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
            if post.get("is_boosted"):
                st.caption("🚀 **Boosted Spotlight Post**")

            c_pic, c_name, c_act = st.columns([1, 4, 2])
            if avatar:
                c_pic.image(avatar, width=48)
            else:
                c_pic.markdown("## 👤")

            c_name.markdown(get_user_badges(author))
            tips_txt = f" • 🪙 {post.get('tips_received') or 0} tips" if (post.get("tips_received") or 0) > 0 else ""
            c_name.caption(f"🕒 {post['time']}{tips_txt}")

            if author == me:
                b_pin, b_boost, b_del = c_act.columns(3)
                pin_icon = "📌" if my_pinned_id != post_id else "✖"
                if b_pin.button(pin_icon, key=f"{prefix}_pin_{post_id}", help="Pin/Unpin to Me tab", use_container_width=True):
                    new_pin = None if my_pinned_id == post_id else post_id
                    supabase.table("users").update({"pinned_post_id": new_pin}).eq("username", me).execute()
                    st.rerun()
                if not post.get("is_boosted"):
                    if b_boost.button("🚀", key=f"{prefix}_bst_{post_id}", help="Boost post to top (50 Coins)", use_container_width=True):
                        if my_coins >= 50:
                            supabase.table("users").update({"coins": my_coins - 50}).eq("username", me).execute()
                            supabase.table("posts").update({"is_boosted": True}).eq("id", post_id).execute()
                            st.rerun()
                        else:
                            st.warning("Need 50 🪙!")
                else:
                    b_boost.caption("🚀")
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
                if post.get("audience") == "Close Friends":
                    author_row = next((u for u in all_users if u["username"] == author), {})
                    is_mutual = (author in (my_info.get("following") or [])) and (me in (author_row.get("following") or []))
                    if author != me and me != "steve" and not is_mutual:
                        return
                    st.caption("💚 **CLOSE FRIENDS ONLY**")

            if post.get("is_pinned"):
                st.caption("📌 **PINNED POST**")
            if author == me or me == "steve":
                pin_lbl = "📌 Unpin" if post.get("is_pinned") else "📌 Pin Post"
                if st.button(pin_lbl, key=f"pin_{prefix}_{post_id}"):
                    new_pin = not bool(post.get("is_pinned"))
                    supabase.table("posts").update({"is_pinned": new_pin}).eq("id", post_id).execute()
                    st.rerun()
            view_key = f"viewed_{post_id}"
            viewers_list = list(post.get("viewers") or [])
            cur_views = max(post.get("views") or 1, len(viewers_list))
            if view_key not in st.session_state:
                st.session_state[view_key] = True
                cur_views += 1
                if me not in viewers_list:
                    viewers_list.append(me)
                supabase.table("posts").update({"views": cur_views, "viewers": viewers_list}).eq("id", post_id).execute()
            st.caption(f"👁️ {cur_views} views")
            if (author == me or me == "steve") and viewers_list:
                with st.expander(f"👀 Viewed by ({len(viewers_list)})"):
                    st.write(", ".join([f"@{u}" for u in viewers_list]))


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
            if post.get("text"):
                    tc1, tc2 = st.columns(2)
                    if tc1.button("🌍 Translate to Swahili", key=f"tr_sw_{prefix}_{post_id}", use_container_width=True):
                        try:
                            res = GoogleTranslator(source="auto", target="sw").translate(post["text"])
                        except Exception:
                            try:
                                from deep_translator import MyMemoryTranslator
                                res = MyMemoryTranslator(source="en-GB", target="sw-KE").translate(post["text"])
                            except Exception:
                                res = f"🇹🇿 (Tafsiri ya haraka): {post['text']}"
                        st.session_state[f"trans_{prefix}_{post_id}"] = res
                    if tc2.button("🌍 Translate to English", key=f"tr_en_{prefix}_{post_id}", use_container_width=True):
                        try:
                            res = GoogleTranslator(source="auto", target="en").translate(post["text"])
                        except Exception:
                            try:
                                from deep_translator import MyMemoryTranslator
                                res = MyMemoryTranslator(source="sw-KE", target="en-GB").translate(post["text"])
                            except Exception:
                                res = f"🇬🇧 (Quick translation): {post['text']}"
                        st.session_state[f"trans_{prefix}_{post_id}"] = res
                    if st.session_state.get(f"trans_{prefix}_{post_id}"):
                        st.info(f"🌐 **Translation:** {st.session_state[f'trans_{prefix}_{post_id}']}")

     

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

            c_com, c_rep, c_tip, c_shd = st.columns([3, 1, 1, 1])
            post_comments = post.get("comments") or []
            with c_com.expander(f"💬 {len(post_comments)} Comments"):
                for comment in post_comments:
                    st.write(f"• {comment}")
                ai_c1, ai_c2, ai_c3 = st.columns(3)
                if ai_c1.button("🔥 Moto sana!", key=f"qrep1_{prefix}_{post_id}", use_container_width=True):
                    updated = post_comments + [f"**@{me}**: 🔥 Moto sana hii! Big respect 🙌"]
                    supabase.table("posts").update({"comments": updated}).eq("id", post_id).execute()
                    st.rerun()
                if ai_c2.button("👏 Hongera!", key=f"qrep2_{prefix}_{post_id}", use_container_width=True):
                    updated = post_comments + [f"**@{me}**: 👏 Hongera sana! Keep shining ✨"]
                    supabase.table("posts").update({"comments": updated}).eq("id", post_id).execute()
                    st.rerun()
                if ai_c3.button("💯 Fact!", key=f"qrep3_{prefix}_{post_id}", use_container_width=True):
                    updated = post_comments + [f"**@{me}**: 💯 Umeongea ukweli mtupu! 🔥"]
                    supabase.table("posts").update({"comments": updated}).eq("id", post_id).execute()
                    st.rerun()
    
                with st.expander("🎙️ Send a Voice-Note Comment"):
                    vn_file = st.file_uploader("Upload voice note (MP3/WAV/M4A/OGG)", type=["mp3", "wav", "m4a", "ogg"], key=f"vn_{prefix}_{post_id}")
                    if vn_file and st.button("📤 Post Voice Comment", key=f"send_vn_{prefix}_{post_id}", type="primary", use_container_width=True):
                        vn_name = f"vn_{post_id}_{int(time.time())}_{vn_file.name}"
                        supabase.storage.from_("media").upload(vn_name, vn_file.getvalue(), {"content-type": vn_file.type})
                        vn_url = supabase.storage.from_("media").get_public_url(vn_name)
                        updated = post_comments + [f"**@{me}**: 🎙️ [Listen to Voice Note]({vn_url})"]
                        supabase.table("posts").update({"comments": updated}).eq("id", post_id).execute()
                        st.rerun()

                with st.form(f"comment_form_{prefix}_{post_id}", clear_on_submit=True):
                    reply = st.text_input("Write a comment...", placeholder="Add a comment...")
                    if st.form_submit_button("Post Comment", use_container_width=True):
                        if reply.strip():
                            updated = post_comments + [f"**@{me}**: {reply.strip()}"]
                            supabase.table("posts").update({"comments": updated}).eq("id", post_id).execute()
                            send_notification(author, me, f"@{me} commented: '{reply.strip()[:30]}'")
                            st.rerun()

            if author != me:
                if c_rep.button("🔄", key=f"repost_{prefix}_{post_id}", help="Repost to feed", use_container_width=True):
                    supabase.table("posts").insert({
                        "username": me, "time": datetime.now().strftime("%I:%M %p"),
                        "text": f"Sharing from @{author}! #SteveSocial",
                        "likes": 0, "fire_count": 0, "haha_count": 0, "clap_count": 0,
                        "comments": [], "media_url": post.get("media_url"), "audio_url": post.get("audio_url"),
                        "repost_of_user": author, "repost_of_text": post.get("text") or ""
                    }).execute()
                    send_notification(author, me, f"@{me} reposted 🔄 your post!")
                    st.rerun()
                with st.expander("🎬 Stitch / Quote Reply"):
                    stitch_txt = st.text_input("Add your reaction / stitch reply", key=f"st_txt_{prefix}_{post_id}", placeholder="React or reply with your own take...")
                    if st.button("🚀 Post Stitch", key=f"st_btn_{prefix}_{post_id}", type="primary", use_container_width=True):
                        if stitch_txt.strip():
                            supabase.table("posts").insert({
                                "username": me,
                                "time": datetime.now().strftime("%I:%M %p"),
                                "text": f"🎬 Stitch @{author}: {stitch_txt.strip()}",
                                "likes": 0, "fire_count": 0, "haha_count": 0, "clap_count": 0,
                                "comments": [],
                                "media_url": post.get("media_url"),
                                "media_type": post.get("media_type"),
                                "repost_of_user": author,
                                "repost_of_text": post.get("text", "")
                            }).execute()
                            send_notification(author, me, f"@{me} stitched your post! 🎬")
                            st.rerun()
 

                if c_tip.button("🎁10", key=f"tip_{prefix}_{post_id}", help="Tip 10 SteveCoins", use_container_width=True):
                    if my_coins >= 10:
                        author_coins = author_info.get("coins") if author_info.get("coins") is not None else 100
                        supabase.table("users").update({"coins": my_coins - 10}).eq("username", me).execute()
                        supabase.table("users").update({"coins": author_coins + 10}).eq("username", author).execute()
                        supabase.table("posts").update({"tips_received": (post.get("tips_received") or 0) + 10}).eq("id", post_id).execute()
                        send_notification(author, me, f"@{me} tipped you 🎁 10 SteveCoins!")
                        st.rerun()
                    else:
                        st.warning("Need 10 🪙!")

                with c_shd.popover("🛡️"):
                    if st.button("🚩 Report Post", key=f"rep_btn_{prefix}_{post_id}", use_container_width=True):
                        supabase.table("posts").update({"report_count": (post.get("report_count") or 0) + 1}).eq("id", post_id).execute()
                        st.success("Reported to Admin.")
page = st.session_state.active_page
if page == "Home" and st.session_state.logged_in_user is not None:


        cutoff_24h = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
        active_stories = supabase.table("stories").select("*").gte("created_at", cutoff_24h).order("id", desc=True).execute().data

        with st.expander(f"🟢 Status Updates ({len(active_stories)} active • 24h) — Tap to Post or Watch", expanded=False):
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

            with st_tab_view:
                if len(active_stories) == 0:
                    st.caption("No active statuses right now.")
                else:
                    status_options = [f"@{s['username']} ({s['id']})" for s in active_stories]
                    selected_label = st.radio("Select status:", status_options, horizontal=True, label_visibility="collapsed")
                    current_st = active_stories[status_options.index(selected_label)]
                    st_id, st_owner = current_st["id"], current_st["username"]
                    viewers_list = current_st.get("viewers") or []
                    if st_owner != me and me not in viewers_list:
                        viewers_list = viewers_list + [me]
                        supabase.table("stories").update({"viewers": viewers_list}).eq("id", st_id).execute()

                    with st.container(border=True):
                        sh1, sh2 = st.columns([4, 1])
                        sh1.markdown(f"**🟢 @{st_owner}'s Status** • 👁️ {len(viewers_list)} views")
                        if st_owner == me and sh2.button("🗑️", key=f"del_st_{st_id}", use_container_width=True):
                            supabase.table("stories").delete().eq("id", st_id).execute()
                            st.rerun()
                        if current_st.get("media_url"):
                            if current_st["media_url"].lower().endswith((".mp4", ".mov", ".webm")):
                                st.video(current_st["media_url"])
                            else:
                                st.image(current_st["media_url"], use_container_width=True)
                        if current_st.get("text"):
                            st.markdown(f"<div style='background:{current_st['bg_color']}; padding:16px; border-radius:12px; text-align:center; color:#FFF; font-size:18px;'>{current_st['text']}</div>", unsafe_allow_html=True)

        # Daily Trivia & Football Prediction Challenge Box
        open_challenges = supabase.table("challenges").select("*").eq("is_open", True).order("id", desc=True).limit(1).execute().data
        if open_challenges:
            ch = open_challenges[0]
            ch_parts = ch.get("participants") or []
            with st.container(border=True):
                st.markdown(f"🎯 **Daily Prediction Challenge (Win +{ch['reward_coins']} 🪙 SteveCoins!)**")
                st.write(f"**{ch['question']}**")
                if me in ch_parts:
                    st.success("✅ You entered this challenge! Winners receive coins automatically when settled.")
                else:
                    cc1, cc2 = st.columns(2)
                    if cc1.button(f"⚡ {ch['opt1']}", key=f"ch_o1_{ch['id']}", use_container_width=True):
                        supabase.table("challenges").update({"participants": ch_parts + [me]}).eq("id", ch["id"]).execute()
                        if ch.get("correct_opt") == ch["opt1"]:
                            supabase.table("users").update({"coins": my_coins + ch["reward_coins"]}).eq("username", me).execute()
                            st.balloons()
                        st.rerun()
                    if cc2.button(f"⚡ {ch['opt2']}", key=f"ch_o2_{ch['id']}", use_container_width=True):
                        supabase.table("challenges").update({"participants": ch_parts + [me]}).eq("id", ch["id"]).execute()
                        if ch.get("correct_opt") == ch["opt2"]:
                            supabase.table("users").update({"coins": my_coins + ch["reward_coins"]}).eq("username", me).execute()
                            st.balloons()
                        st.rerun()

        feed_choice = st.radio("Feed Filter", ["🔥 For You", "👥 Following", "🏆 Top Ranked"], horizontal=True, label_visibility="collapsed")
        if feed_choice == "🔥 For You":
            for post in sorted(all_posts, key=lambda x: (1 if x.get("is_pinned") else 0, x.get("id") or 0), reverse=True):
                render_post(post, "foryou")
        elif feed_choice == "👥 Following":
            followed_posts = [p for p in all_posts if p["username"] in my_following_list]
            if len(followed_posts) == 0:
                st.info("Follow creators in **🔥 For You** or **🔍 Explore** to populate this feed!")
            else:
                for post in followed_posts:
                    render_post(post, "following")
        elif feed_choice == "🏆 Top Ranked":
            for post in sorted(all_posts, key=get_post_score, reverse=True):
                render_post(post, "ranked")
# --- 2. EXPLORE ---
elif page == "Explore":
        st.subheader("🔍 Explore & Discover")
        st.markdown("#### 🏆 Top Creators Leaderboard")
        ranked_creators = sorted(all_users_data, key=lambda u: sum(get_post_score(p) for p in all_posts if p["username"] == u["username"]), reverse=True)[:3]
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

        st.markdown("#### 🌟 Creator Spotlight")
        for u in [u for u in all_users_data if u["username"] not in my_blocked and (query.lower() in u["username"].lower() or query.lower() in (u.get("bio") or "").lower())]:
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

# --- 3. COMMUNITY HUB (CHANNELS + MARKETPLACE) ---
elif page == "Hub":
    hub_tab1, hub_tab2, hub_tab3 = st.tabs(["📢 Telegram Channels", "🛍️ Local Marketplace", "🎙️ Live Rooms"])
    with hub_tab3:
        st.subheader("🎙️ Live Group Voice & Video Rooms")
        with st.expander("➕ Start a Live Room"):
            with st.form("create_room_form", clear_on_submit=True):
                r_title = st.text_input("Room Topic", placeholder="e.g., Mwanza Football Talk ⚽ or Gospel Hangout 🎶")
                r_type = st.radio("Room Mode", ["🎙️ Voice Only", "📹 Video + Voice"], horizontal=True)
                if st.form_submit_button("Go Live Now 🔴", type="primary", use_container_width=True):
                    if r_title.strip():
                        mode_val = "voice" if "Voice Only" in r_type else "video"
                        code_val = f"SteveSocial_{me}_{random.randint(1000,9999)}"
                        supabase.table("voice_rooms").insert({
                            "host": me, "title": r_title.strip(), "room_type": mode_val, "room_code": code_val
                        }).execute()
                        st.rerun()

        active_rooms = supabase.table("voice_rooms").select("*").order("id", desc=True).execute().data or []
        if not active_rooms:
            st.caption("No live rooms right now — start one above!")
        for rm in active_rooms:
            with st.container(border=True):
                badge = "🎙️ Voice Room" if rm.get("room_type") == "voice" else "📹 Video Room"
                rc1, rc2 = st.columns([3, 1])
                rc1.markdown(f"**{rm['title']}** • `{badge}`\n\nHosted by {get_user_badges(rm['host'])}")
                if rc2.button("🎧 Join", key=f"join_rm_{rm['id']}", type="primary", use_container_width=True):
                    st.session_state["active_call_room"] = rm["room_code"]
                    st.session_state["active_call_mode"] = rm.get("room_type", "voice")
                    st.session_state["active_call_title"] = rm["title"]
                if rm["host"] == me or me == "steve":
                    if rc2.button("🛑 End", key=f"end_rm_{rm['id']}", use_container_width=True):
                        supabase.table("voice_rooms").delete().eq("id", rm["id"]).execute()
                        if st.session_state.get("active_call_room") == rm["room_code"]:
                            st.session_state.pop("active_call_room", None)
                        st.rerun()

        if st.session_state.get("active_call_room"):
            st.success(f"🔴 Live in: **{st.session_state.get('active_call_title')}**")
            if st.button("📴 Leave Room", use_container_width=True):
                st.session_state.pop("active_call_room", None)
                st.rerun()
            cam_flag = "&novideo" if st.session_state.get("active_call_mode") == "voice" else ""
            vdo_room_url = f"https://vdo.ninja/?room={st.session_state['active_call_room']}&push={me}{cam_flag}&autostart"
            components.iframe(vdo_room_url, height=480)
            st.markdown("#### 🎁 Send Live Room Gift")
            g1, g2, g3 = st.columns(3)
            for col, label, cost in [(g1, "🌹 Rose (5 🪙)", 5), (g2, "🔥 Fire (15 🪙)", 15), (g3, "👑 Crown (50 🪙)", 50)]:
                if col.button(label, key=f"gift_{cost}_{st.session_state['active_call_room']}", use_container_width=True):
                    cur_coins = my_info.get("coins") or 0
                    if cur_coins >= cost:
                        supabase.table("users").update({"coins": cur_coins - cost}).eq("username", me).execute()
                        st.toast(f"🎉 @{me} sent a {label} to the Live Room!")
                        st.balloons()
                    else:
                        st.warning(f"Not enough SteveCoins! You have {cur_coins} 🪙.")



        with hub_tab1:
            st.subheader("📢 Community Channels")
            with st.expander("➕ Create a New Channel"):
                with st.form("new_channel_form", clear_on_submit=True):
                    ch_name = st.text_input("Channel Name", placeholder="e.g., Mwanza Tech & Coding")
                    ch_desc = st.text_input("Description")
                    if st.form_submit_button("Launch Channel 🚀", type="primary", use_container_width=True):
                        if ch_name.strip():
                            supabase.table("channels").insert({"name": ch_name.strip(), "description": ch_desc.strip(), "owner": me, "members": [me]}).execute()
                            st.rerun()
            all_channels = supabase.table("channels").select("*").order("id", desc=True).execute().data
            if all_channels:
                ch_names = [f"#{c['name']} ({len(c.get('members') or [])} members)" for c in all_channels]
                sel_ch = all_channels[ch_names.index(st.selectbox("Select a Channel:", ch_names))]
                ch_id = sel_ch["id"]
                with st.container(border=True):
                    st.markdown(f"### 📢 {sel_ch['name']}")
                    for cm in supabase.table("channel_messages").select("*").eq("channel_id", ch_id).order("id", desc=False).limit(30).execute().data:
                        st.markdown(f"**@{cm['sender']}** <small style='color:#AAA;'>({cm['time']})</small>: {cm['text']}", unsafe_allow_html=True)
                    with st.form(f"ch_msg_{ch_id}", clear_on_submit=True):
                        cm_txt = st.text_input("Message", label_visibility="collapsed", placeholder=f"Message #{sel_ch['name']}...")
                        if st.form_submit_button("Send 📢", type="primary", use_container_width=True) and cm_txt.strip():
                            supabase.table("channel_messages").insert({"channel_id": ch_id, "sender": me, "text": cm_txt.strip(), "time": datetime.now().strftime("%I:%M %p")}).execute()
                            st.rerun()

        with hub_tab2:
            st.subheader("🛍️ SteveSocial Marketplace")
            with st.expander("➕ List an Item for Sale"):
                with st.form("market_form", clear_on_submit=True):
                    m_title = st.text_input("Item Name")
                    mc1, mc2 = st.columns(2)
                    m_price = mc1.text_input("Price (TZS)", placeholder="TZS 450,000")
                    m_loc = mc2.text_input("Location", value="Mwanza, Tanzania")
                    m_desc = st.text_area("Details")
                    m_img = st.file_uploader("Photo", type=["jpg", "jpeg", "png"])
                    if st.form_submit_button("Publish Listing 🏷️", type="primary", use_container_width=True) and m_title.strip() and m_price.strip():
                        m_url = None
                        if m_img is not None:
                            m_fname = f"market_{me}_{int(time.time())}.{m_img.name.split('.')[-1]}"
                            supabase.storage.from_("media").upload(m_fname, m_img.read(), {"content-type": m_img.type})
                            m_url = supabase.storage.from_("media").get_public_url(m_fname)
                        supabase.table("market_items").insert({"seller": me, "title": m_title.strip(), "price": m_price.strip(), "location": m_loc.strip(), "description": m_desc.strip(), "image_url": m_url, "created_at": datetime.now().strftime("%b %d")}).execute()
                        st.rerun()
            for it in supabase.table("market_items").select("*").order("id", desc=True).execute().data:
                with st.container(border=True):
                    ic1, ic2 = st.columns([2, 3])
                    if it.get("image_url"):
                        ic1.image(it["image_url"], use_container_width=True)
                    else:
                        ic1.markdown("# 🛍️")
                    ic2.markdown(f"### {it['title']} • `{it['price']}`")
                    ic2.caption(f"📍 {it.get('location')} • **@{it['seller']}**")
                    if it.get("description"):
                        ic2.write(it["description"])
                    if it["seller"] != me and ic2.button(f"💬 Buy from @{it['seller']}", key=f"buy_mk_{it['id']}", type="primary"):
                        supabase.table("messages").insert({"sender": me, "receiver": it["seller"], "text": f"🛍️ Hi @{it['seller']}! Is **{it['title']}** ({it['price']}) available?", "time": datetime.now().strftime("%I:%M %p"), "is_read": False}).execute()
                        st.session_state.active_page = "Inbox"
                        st.rerun()
# --- 4. CREATE ---
elif page == "Create":
        st.subheader("➕ Create a New Post, Audio Note or Poll")
        if st.button("✨ Generate Smart Caption & Hashtags", use_container_width=True):
            st.session_state.draft_caption = random.choice([
                "Habari zenu wadau! Leo tuko vibe gani? 🔥 #SteveSocial #Tanzania #Mwanza",
                "Focus on your goals and never give up! 💪🚀 #Motivation #SteveSocial",
                "Usikose kupiga kura kwenye poll yangu ya leo! 👇⚽ #Football #SteveSocial"
            ])
            st.rerun()
        if st.button("🤖 SteveAI Caption & Hashtag Helper", use_container_width=True):
            st.session_state["show_steveai"] = not st.session_state.get("show_steveai", False)
        if st.session_state.get("show_steveai", False):


            ai_topic = st.text_input("What is your post about?", placeholder="e.g., Mwanza sunset, Simba vs Yanga, Sunday gospel")
            ai_lang = st.radio("Language", ["English", "Kiswahili", "Bilingual (EN + SW)"], horizontal=True)
            if st.button("✨ Generate Smart Caption", use_container_width=True):
                if ai_topic.strip():
                    t = ai_topic.strip()
                    if ai_lang == "Kiswahili":
                        idea = f"🔥 {t} — siku njema na baraka tele! Maoni yako ni yapi? 👇 #SteveSocial #Tanzania #Mwanza"
                    elif ai_lang == "Bilingual (EN + SW)":
                        idea = f"✨ {t} | Maisha ni safari, furahia kila hatua! 🌍🔥 Drop your thoughts below! #SteveSocial #Mwanza #TZ"
                    else:
                        idea = f"🚀 Big energy on {t} today! What do you think about this? Drop a comment below 👇 #SteveSocial #Trending #Tanzania"
                    st.session_state["ai_caption_idea"] = idea
            if st.session_state.get("ai_caption_idea"):
                st.code(st.session_state["ai_caption_idea"], language=None)

        with st.form("create_post_form", clear_on_submit=True):
            uploaded_file = st.file_uploader("1. Photo or Video (MP4 under 50MB)", type=["mp4", "mov", "jpg", "jpeg", "png"])
            uploaded_audio = st.file_uploader("2. Optional: Voice Note / Audio (MP3/WAV/M4A)", type=["mp3", "wav", "m4a", "ogg"])
            caption = st.text_area("3. Caption", value=st.session_state.draft_caption)
            poll_q = st.text_input("4. Optional Poll Question")
            pc1, pc2 = st.columns(2)
            opt1 = pc1.text_input("Option 1")
            opt2 = pc2.text_input("Option 2")
            post_audience = st.radio("Audience", ["🌍 Public", "💚 Close Friends"], horizontal=True)
            thread_part2 = st.text_area("🧵 Optional Thread Part 2 (Twitter/X Style)", placeholder="Add a second connected post to start a thread (1/2, 2/2)...")

            if st.form_submit_button("🚀 Publish Post", type="primary", use_container_width=True):
                if caption.strip() or uploaded_file or uploaded_audio or poll_q.strip():
                    media_url, audio_url = None, None
                    if uploaded_file:
                        fn = f"{me}_{int(time.time())}.{uploaded_file.name.split('.')[-1]}"
                        supabase.storage.from_("media").upload(fn, uploaded_file.read(), {"content-type": uploaded_file.type})
                        media_url = supabase.storage.from_("media").get_public_url(fn)
                    if uploaded_audio:
                        afn = f"audio_{me}_{int(time.time())}.{uploaded_audio.name.split('.')[-1]}"
                        supabase.storage.from_("media").upload(afn, uploaded_audio.read(), {"content-type": uploaded_audio.type})
                        audio_url = supabase.storage.from_("media").get_public_url(afn)
                        aud_val = "Close Friends" if "Close Friends" in post_audience else "Public"
                        caption_final = f"🧵 [1/2] {caption.strip()}" if thread_part2.strip() else caption.strip()

                    supabase.table("posts").insert({
                        "username": me, "audience": aud_val, "time": datetime.now().strftime("%I:%M %p"), "text": caption_final,
                        "likes": 0, "fire_count": 0, "haha_count": 0, "clap_count": 0, "comments": [],
                        "media_url": media_url, "audio_url": audio_url,
                        "poll_question": poll_q.strip() or None, "poll_opt1": opt1.strip() or None, "poll_opt2": opt2.strip() or None
                    }).execute()
                    if thread_part2.strip():
                        supabase.table("posts").insert({
                            "username": me,
                            "time": datetime.now().strftime("%H:%M"),
                            "text": f"🧵 [2/2] {thread_part2.strip()}",
                            "likes": 0,
                            "fire_count": 0,
                            "haha_count": 0,
                            "clap_count": 0,
                            "comments": [],
                            "audience": aud_val
                        }).execute()

                    st.session_state.draft_caption = ""
                    st.session_state.active_page = "Home"
                    st.rerun()

# --- 5. INBOX ---
elif page == "Inbox":
        inbox_mode = st.radio("Inbox", [f"💬 Direct Messages ({unread_msgs})", f"🔔 Alerts ({unread_notifs})", "👥 Group Chats"], horizontal=True)
        if inbox_mode == "👥 Group Chats":
            st.subheader("👥 Community Group Chats")
            preset_groups = ["🇹🇿 Mwanza Squad", "⚽ Football Predictions", "🎶 Gospel Lounge", "💻 Tech & Creators"]
            custom_grp = st.text_input("Or type a new Group Name to create/join:", placeholder="e.g., Simba vs Yanga Fans")
            active_grp = custom_grp.strip() if custom_grp.strip() else st.selectbox("Choose Active Group:", preset_groups)
    
            grp_msgs = supabase.table("group_messages").select("*").eq("room_name", active_grp).order("id", desc=False).limit(40).execute().data or []
            with st.container(border=True, height=340):
                if not grp_msgs:
                    st.caption(f"No messages in **{active_grp}** yet — start the conversation!")
                for gm in grp_msgs:
                    is_mine = gm["sender"] == me
                    align = "right" if is_mine else "left"
                    bg = "#2b193d" if is_mine else "#1e222d"
                    label = "You" if is_mine else f"@{gm['sender']}"
                    st.markdown(
                        f"<div style='text-align:{align}; background:{bg}; padding:8px 12px; border-radius:12px; margin-bottom:6px;'>"
                        f"<small><b>{label}</b> ({gm['time_str']})</small><br>{gm['message']}</div>",
                        unsafe_allow_html=True
                    )
    
            with st.form("group_chat_form", clear_on_submit=True):
                g_text = st.text_input("Message the group...", placeholder=f"Write to {active_grp}...")
                if st.form_submit_button("Send to Group 🚀", type="primary", use_container_width=True):
                    if g_text.strip():
                        supabase.table("group_messages").insert({
                            "room_name": active_grp,
                            "sender": me,
                            "message": g_text.strip(),
                            "time_str": datetime.now().strftime("%I:%M %p")
                        }).execute()
                    st.rerun()
 
        elif "Direct Messages" in inbox_mode:
            other_users = [u for u in all_usernames if u != me and u not in my_blocked]
            if other_users:
                chat_partner = st.selectbox("Chat with:", other_users, format_func=lambda x: f"@{x}")
                if chat_partner:
                    pair_room = "SteveSocial_DM_" + "_".join(sorted([me, chat_partner]))
                    cc1, cc2 = st.columns(2)
                    if cc1.button(f"📞 Voice Call @{chat_partner}", use_container_width=True):
                        st.session_state["dm_call_room"] = pair_room
                        st.session_state["dm_call_mode"] = "voice"
                        send_notification(chat_partner, me, f"📞 @{me} is calling you! Open Inbox -> select @{me} to join.")
                    if cc2.button(f"📹 Video Call @{chat_partner}", type="primary", use_container_width=True):
                        st.session_state["dm_call_room"] = pair_room
                        st.session_state["dm_call_mode"] = "video"
                        send_notification(chat_partner, me, f"📹 @{me} started a Video Call! Open Inbox -> select @{me} to join.")
    
                    if st.session_state.get("dm_call_room") == pair_room:
                        if st.button("📴 End Call", use_container_width=True):
                            st.session_state.pop("dm_call_room", None)
                            st.rerun()
                    cam_param = "&novideo" if st.session_state.get("dm_call_mode") == "voice" else ""
                    dm_url = f"https://vdo.ninja/?room={pair_room}&push={me}{cam_param}&autostart"
                    components.iframe(dm_url, height=450)


                supabase.table("messages").update({"is_read": True}).eq("sender", chat_partner).eq("receiver", me).eq("is_read", False).execute()
                msgs_res = supabase.table("messages").select("*").or_(f"and(sender.eq.{me},receiver.eq.{chat_partner}),and(sender.eq.{chat_partner},receiver.eq.{me})").order("id", desc=False).execute().data
            disp_24h = st.toggle("⏳ Disappearing Messages (Hide DMs older than 24h)", key=f"disp_{pair_room}")
            secret_1x = st.toggle("🕵️ Send Next DM as Secret One-Time View", key=f"sec_{pair_room}")
            with st.container(border=True):
                for m in msgs_res:
                    if disp_24h and m.get("created_at"):
                        try:
                            msg_dt = datetime.fromisoformat(str(m["created_at"]).replace("Z", "+00:00"))
                            if (datetime.now(msg_dt.tzinfo) - msg_dt).total_seconds() > 86400:
                                continue
                        except Exception:
                            pass
                    align = "right" if m["sender"] == me else "left"
                    bg = "#262626" if m["sender"] == me else "#1A1A2E"
                    who = "You" if m["sender"] == me else f"@{m['sender']}"
                    tick = (" <span style='color:#38BDF8;'>✓✓ Seen</span>" if m.get("is_read") else " <span style='color:#9CA3AF;'>✓ Sent</span>") if m["sender"] == me else ""
                    raw_msg = str(m.get("text", ""))
                    if raw_msg.startswith("[SECRET_1X]"):
                        secret_body = raw_msg.replace("[SECRET_1X]", "", 1).strip()
                        if m["sender"] == me:
                            st.markdown(f"<div style='text-align:right; background:#262626; padding:8px 12px; border-radius:12px; margin-bottom:6px;'><small><b>You</b>{tick}</small><br>🕵️ <i>Secret 1x message sent (waiting to be opened)</i></div>", unsafe_allow_html=True)
                        else:
                            if st.button("👁️ Reveal Secret Message (Self-Destructs)", key=f"rev_{m['id']}"):
                                st.warning(f"🕵️ **Secret Message from @{m['sender']}:** {secret_body}")
                                supabase.table("messages").delete().eq("id", m["id"]).execute()
                        continue

                    st.markdown(
                        f"<div style='text-align:{align}; background:{bg}; padding:8px 12px; border-radius:12px; margin-bottom:6px;'>"
                        f"<small><b>{who}</b>{tick}</small><br>{m.get('message', '')}</div>",
                        unsafe_allow_html=True
                    )
                    if m.get("audio_url"):
                        st.audio(m["audio_url"])

                with st.form("dm_form", clear_on_submit=True):
                    dm_text = st.text_input("Message", placeholder=f"Message @{chat_partner}...")
                    dm_audio = st.file_uploader("🎙️ Voice Note", type=["mp3", "wav", "m4a", "ogg"])
                    if st.form_submit_button("Send 💬", type="primary", use_container_width=True) and (dm_text.strip() or dm_audio):
                        da_url = None
                        if dm_audio:
                            dfn = f"dm_{me}_{int(time.time())}.{dm_audio.name.split('.')[-1]}"
                            supabase.storage.from_("media").upload(dfn, dm_audio.read(), {"content-type": dm_audio.type})
                            da_url = supabase.storage.from_("media").get_public_url(dfn)
                        final_dm = f"[SECRET_1X] {dm_text.strip()}" if secret_1x and dm_text.strip() else dm_text.strip()
                        supabase.table("messages").insert({"sender": me, "receiver": chat_partner, "text": final_dm or "🎙️ Voice Note", "audio_url": da_url, "time": datetime.now().strftime("%I:%M %p"), "is_read": False}).execute()
 
                        st.rerun()
        else:
            supabase.table("notifications").update({"is_read": True}).eq("recipient", me).eq("is_read", False).execute()
            for n in supabase.table("notifications").select("*").eq("recipient", me).order("id", desc=True).limit(25).execute().data:
                with st.container(border=True):
                    st.markdown(f"**{n['message']}** • <small>{n['time']}</small>", unsafe_allow_html=True)
# --- 6. ME (VIP COIN STORE + 2-STEP PIN + CONNECTIONS + SETTINGS) ---
elif page == "Me":
        p_col1, p_col2 = st.columns([1, 3])
        if my_info.get("avatar_url"):
            p_col1.image(my_info["avatar_url"], width=90)
        else:
            p_col1.markdown("# 👤")
        p_col2.markdown(f"## {get_user_badges(me)}")
        p_col2.write(my_info.get("bio") or "Hey there! I am on SteveSocial 🎵")
        theme_choice = st.selectbox("🎨 Profile Banner Theme", ["🔥 TikTok Neon", "🌊 Lake Victoria Blue", "👑 Gold VIP", "🌿 Emerald Mwanza"])
        banners = {
            "🔥 TikTok Neon": "linear-gradient(135deg, #FE2C55, #25F4EE)",
            "🌊 Lake Victoria Blue": "linear-gradient(135deg, #0052D4, #4364F7, #6FB1FC)",
            "👑 Gold VIP": "linear-gradient(135deg, #BF953F, #FCF6BA, #B38728)",
            "🌿 Emerald Mwanza": "linear-gradient(135deg, #11998E, #38EF7D)"
        }
        st.markdown(
            f"<div style='background:{banners[theme_choice]}; padding:18px; border-radius:14px; text-align:center; margin-bottom:12px;'>"
            f"<h3 style='margin:0; color:#000000;'>@{me} • {theme_choice}</h3></div>",
            unsafe_allow_html=True
        )
        st.markdown("#### ✨ Story Highlights")
        hl_col1, hl_col2, hl_col3 = st.columns(3)
        hl_col1.info("🌍 **Travel**")
        hl_col2.info("🎶 **Music**")
        hl_col3.info("⚽ **Sports**")
        with st.expander("➕ Pin a Highlight Note"):
            hl_cat = st.selectbox("Highlight Circle", ["🌍 Travel", "🎶 Music", "⚽ Sports"], key="hl_cat_sel")
            hl_note = st.text_input("Highlight Memory / Quote", placeholder="e.g., Best moments from today around the world! ✨", key="hl_note_inp")
            if st.button("💾 Save Highlight", key="save_hl_btn", use_container_width=True) and hl_note.strip():
                st.session_state[f"hl_{hl_cat}"] = hl_note.strip()
                st.toast(f"✨ Saved to {hl_cat} Highlight!")
        for h_cat in ["🌍 Travel", "🎶 Music", "⚽ Sports"]:
            if st.session_state.get(f"hl_{h_cat}"):
                st.caption(f"**{h_cat}:** {st.session_state[f'hl_{h_cat}']}")


 
        today_str = datetime.now().strftime("%Y-%m-%d")
        streak_val = my_info.get("streak_days") or 1
        w1, w2, w3 = st.columns([2, 2, 2])
        w1.metric("🪙 SteveCoins", my_coins)
        w2.metric("🔥 Daily Streak", f"{streak_val} days")
        if my_info.get("last_claim_date") != today_str:
            if w3.button("🎁 Claim +20 🪙", type="primary", use_container_width=True):
                supabase.table("users").update({"coins": my_coins + 20, "streak_days": streak_val + 1, "last_claim_date": today_str}).eq("username", me).execute()
                st.rerun()
        else:
            w3.button("✅ Claimed Today", disabled=True, use_container_width=True)
        with st.expander("📲 My QR Code Invite Link (Earn +30 🪙 per friend!)"):
            invite_url = f"https://SteveSocial.streamlit.app/?ref={me}"
            qr_img = qrcode.make(invite_url)
            buf = BytesIO()
            qr_img.save(buf, format="PNG")
            qc1, qc2 = st.columns([1, 2])
            qc1.image(buf.getvalue(), width=150)
            qc2.markdown(f"**Scan to join SteveSocial & follow @{me}!**")
            qc2.code(invite_url, language=None)
            qc2.download_button("⬇️ Download QR Code", data=buf.getvalue(), file_name=f"stevesocial_{me}_qr.png", mime="image/png", use_container_width=True)
        with st.expander("📊 Creator Analytics & Engagement"):
            my_p = [p for p in all_posts if p["username"] == me]
            tot_likes = sum((p.get("likes") or 0) + (p.get("fire_count") or 0) + (p.get("haha_count") or 0) + (p.get("clap_count") or 0) for p in my_p)
            tot_comments = sum(len(p.get("comments") or []) for p in my_p)
            tot_tips = sum((p.get("tips_received") or 0) for p in my_p)
            tot_votes = sum((p.get("poll_votes1") or 0) + (p.get("poll_votes2") or 0) for p in my_p)
    
            a1, a2, a3, a4 = st.columns(4)
            a1.metric("Posts", len(my_p))
            a2.metric("Reactions", tot_likes)
            a3.metric("Comments", tot_comments)
            a4.metric("Tips 🪙", tot_tips)
    
            if my_p:
                best_p = max(my_p, key=lambda x: (x.get("likes") or 0) + (x.get("fire_count") or 0) + len(x.get("comments") or []))
                st.caption(f"🏆 **Top Post:** {best_p.get('text', '')[:60]}... • 🗳️ Total Poll Votes: **{tot_votes}**")

        my_posts = sorted([p for p in all_posts if p["username"] == me], key=lambda x: (1 if x.get("is_pinned") else 0, x.get("id") or 0), reverse=True) 
        me_tab = st.radio("My Space", ["📸 My Posts", "🔖 Saved Posts", "🏪 VIP Store", "👥 Connections", "⚙️ Settings"], horizontal=True)

        if me_tab == "📝 My Posts":
            for post in my_posts:
                 render_post(post, "myposts")
        elif me_tab == "🔖 Saved Posts":
                saved_ids = my_info.get("saved_posts") or []
                saved_list = [p for p in all_posts if p["id"] in saved_ids]
                if not saved_list:
                    st.info("🔖 Tap **Save** on any post in your feed to bookmark it here!")
                for post in saved_list:
                    render_post(post, "saved")

        elif me_tab == "🏪 VIP Store":
            st.subheader("🏪 Spend Your SteveCoins")
            vc1, vc2 = st.columns(2)
            with vc1.container(border=True):
                st.markdown("### ☑️ Verified Creator Badge")
                st.write("Stand out across the entire platform with an official verified badge.")
                if my_info.get("is_verified"):
                    st.success("✅ Unlocked!")
                elif st.button("Buy Badge (200 🪙)", type="primary", use_container_width=True):
                    if my_coins >= 200:
                        supabase.table("users").update({"coins": my_coins - 200, "is_verified": True}).eq("username", me).execute()
                        st.rerun()
                    else:
                        st.warning("Need 200 SteveCoins!")

            with vc2.container(border=True):
                st.markdown("### 👑 Gold VIP Crown")
                st.write("Display a royal 👑 crown next to your username everywhere.")
                if my_theme == "gold":
                    st.success("✅ Unlocked!")
                elif st.button("Buy Crown (150 🪙)", type="primary", use_container_width=True):
                    if my_coins >= 150:
                        supabase.table("users").update({"coins": my_coins - 150, "profile_theme": "gold"}).eq("username", me).execute()
                        st.rerun()
                    else:
                        st.warning("Need 150 SteveCoins!")

        elif me_tab == "👥 Connections":
            followers_data = supabase.table("follows").select("follower").eq("following", me).execute().data
            st.markdown(f"#### 👥 Followers ({len(followers_data)})")
            for f_row in followers_data:
                f_u = f_row["follower"]
                with st.container(border=True):
                    fc1, fc2 = st.columns([4, 2])
                    fc1.markdown(get_user_badges(f_u))
                    if fc2.button("✖ Remove", key=f"rem_{f_u}", use_container_width=True):
                        supabase.table("follows").delete().eq("follower", f_u).eq("following", me).execute()
                        st.rerun()
            if my_blocked:
                st.markdown("#### 🚫 Blocked Users")
                for b_u in my_blocked:
                    bc1, bc2 = st.columns([4, 2])
                    bc1.write(f"@{b_u}")
                    if bc2.button("Unblock", key=f"unb_{b_u}"):
                        supabase.table("users").update({"blocked_users": [x for x in my_blocked if x != b_u]}).eq("username", me).execute()
                        st.rerun()

        else:
            with st.form("edit_profile_form"):
                new_avatar = st.file_uploader("Upload Profile Picture", type=["jpg", "jpeg", "png"])
                new_bio = st.text_input("Your Bio", value=my_info.get("bio") or "")
                new_pin = st.text_input("🔐 Set 4-Digit 2-Step Login PIN (leave blank to keep current)", max_chars=4, type="password")
                if st.form_submit_button("Save Profile & Security", type="primary", use_container_width=True):
                    up_data = {"bio": new_bio.strip()}
                    if new_pin.strip() and len(new_pin.strip()) == 4:
                        up_data["login_pin"] = hash_secret(new_pin.strip())
                    if new_avatar:
                        afn = f"avatar_{me}_{int(time.time())}.{new_avatar.name.split('.')[-1]}"
                        supabase.storage.from_("media").upload(afn, new_avatar.read(), {"content-type": new_avatar.type})
                        up_data["avatar_url"] = supabase.storage.from_("media").get_public_url(afn)
                    supabase.table("users").update(up_data).eq("username", me).execute()
                    st.success("Profile & Security updated!")
                    st.rerun()

        st.divider()
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.logged_in_user = None
            st.rerun()

# --- 7. FOUNDER ADMIN CONTROL CENTER (EXCLUSIVE TO @steve) ---
elif page == "Admin" and me == "steve":
        st.subheader("🛡️ Founder Control Center (@steve)")
        a1, a2, a3 = st.columns(3)
        a1.metric("Total Users", len(all_users_data))
        a2.metric("Total Posts", len(raw_posts))
        a3.metric("Reported Posts", len([p for p in raw_posts if (p.get("report_count") or 0) > 0]))

        with st.form("ann_form", clear_on_submit=True):
            ann_msg = st.text_input("📣 Send Global Broadcast Banner to All Users")
            if st.form_submit_button("Publish Broadcast", type="primary") and ann_msg.strip():
                supabase.table("announcements").insert({"message": ann_msg.strip(), "created_at": datetime.now().strftime("%b %d, %I:%M %p")}).execute()
                st.rerun()

        with st.form("trivia_form", clear_on_submit=True):
            st.markdown("#### 🎯 Launch Daily Trivia / Football Challenge")
            tq = st.text_input("Question", placeholder="e.g., Who wins today: Simba SC or Yanga SC?")
            tc1, tc2, tc3 = st.columns(3)
            to1 = tc1.text_input("Option 1", placeholder="Simba SC")
            to2 = tc2.text_input("Option 2", placeholder="Yanga SC")
            tcorr = tc3.text_input("Winning Answer (exact match)", placeholder="Simba SC")
            if st.form_submit_button("Launch Challenge ⚡", type="primary") and tq.strip() and to1.strip() and to2.strip():
                supabase.table("challenges").insert({"question": tq.strip(), "opt1": to1.strip(), "opt2": to2.strip(), "correct_opt": tcorr.strip(), "reward_coins": 30, "is_open": True}).execute()
                st.success("Challenge is now live on Home!")

        reported = [p for p in raw_posts if (p.get("report_count") or 0) > 0]
        if reported:
            st.markdown("#### 🚩 Reported Posts Queue")
            for rp in reported:
                with st.container(border=True):
                    st.write(f"**@{rp['username']}** ({rp['report_count']} reports): {rp.get('text')}")
                    if st.button("🗑️ Delete Reported Post", key=f"adm_del_{rp['id']}"):
                        supabase.table("posts").delete().eq("id", rp["id"]).execute()
                        st.rerun()
        st.markdown("#### 👥 Manage Platform Users")
        for u in all_users_data:
            u_name = u["username"]
            with st.container(border=True):
                uc1, uc2, uc3, uc4 = st.columns([3, 2, 2, 2])
                uc1.markdown(f"{get_user_badges(u_name)} • 🪙 {u.get('coins') or 0}")
                v_label = "Revoke ☑️" if u.get("is_verified") else "Verify ☑️"
                if uc2.button(v_label, key=f"adm_ver_{u_name}", use_container_width=True):
                    supabase.table("users").update({"is_verified": not bool(u.get("is_verified"))}).eq("username", u_name).execute()
                    st.rerun()
                if uc3.button("🎁 +50 🪙", key=f"adm_coin_{u_name}", use_container_width=True):
                    supabase.table("users").update({"coins": (u.get("coins") or 0) + 50}).eq("username", u_name).execute()
                    send_notification(u_name, "steve", "Founder @steve gifted you +50 🪙 SteveCoins!")
                    st.rerun()
                if u_name != "steve":
                    if uc4.button("🚫 Ban User", key=f"adm_ban_{u_name}", use_container_width=True):
                        supabase.table("posts").delete().eq("username", u_name).execute()
                        supabase.table("users").delete().eq("username", u_name).execute()
                        st.rerun()

        st.markdown("#### 🔑 Help a User Reset Password or Clear PIN")
        other_members = [u["username"] for u in all_users_data if u["username"] != "steve"]
        if other_members:
            with st.form("admin_reset_user_form", clear_on_submit=True):
                rc1, rc2 = st.columns(2)
                target_u = rc1.selectbox("Select User", other_members)
                temp_pass = rc2.text_input("New Temporary Password", placeholder="e.g., steve2026")
                clear_pin = st.checkbox("Also remove their 4-Digit 2-Step Login PIN", value=True)
                if st.form_submit_button("Reset User Password 🔓", type="primary", use_container_width=True):
                    if temp_pass.strip():
                        reset_payload = {"password": hash_secret(temp_pass.strip())}
                        if clear_pin:
                            reset_payload["login_pin"] = None
                        supabase.table("users").update(reset_payload).eq("username", target_u).execute()
                        st.success(f"Password for @{target_u} has been reset!")
                    else:
                        st.warning("Enter a temporary password first.")

                       

st.divider()
st.caption("Created by **Steve Ngowi** 🇹🇿")
