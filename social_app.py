import streamlit as st
from supabase import create_client, ClientOptions
from datetime import datetime
import time
import re
from collections import Counter

st.set_page_config(page_title="SteveSocial", page_icon="🎵", layout="centered")

# --- HIGH-CONTRAST TIKTOK DARK THEME CSS ---
st.markdown("""
<style>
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
    div.stButton > button[kind="secondary"], div.stFormSubmitButton > button[kind="secondary"] {
        background-color: #1F1F1F !important;
        color: #FFFFFF !important;
        border: 1px solid #444444 !important;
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
    st.session_state.active_page = "For You"
if "selected_hashtag" not in st.session_state:
    st.session_state.selected_hashtag = ""

# --- 2. LOGIN, SIGN-UP & PASSWORD RESET SCREEN ---
if st.session_state.logged_in_user is None:
    st.markdown("<h1 style='text-align: center;'>🎵 SteveSocial</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #AAAAAA;'>Watch, Share, Explore & Chat</p>", unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["🔑 Login", "✨ Create Account", "🔓 Reset Password"])

    with tab1:
        with st.form("login_form"):
            login_user = st.text_input("Username")
            login_pass = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login", type="primary", use_container_width=True)
            if submitted:
                clean_user = login_user.strip().lower()
                clean_pass = login_pass.strip()
                res = supabase.table("users").select("*").eq("username", clean_user).eq("password", clean_pass).execute()
                if len(res.data) > 0:
                    st.session_state.logged_in_user = clean_user
                    st.session_state.active_page = "For You"
                    st.rerun()
                else:
                    st.error("Wrong username or password.")

    with tab2:
        with st.form("signup_form"):
            new_user = st.text_input("Choose a Username")
            new_pass = st.text_input("Choose a Password", type="password")
            sec_q = st.selectbox("Security Question (for password recovery):", [
                "What is your favorite city?",
                "What is your favorite football team?",
                "What was your first school's name?"
            ])
            sec_a = st.text_input("Your Security Answer")
            signed_up = st.form_submit_button("Sign Up", type="primary", use_container_width=True)
            if signed_up:
                clean_new = new_user.strip().lower()
                clean_new_pass = new_pass.strip()
                clean_ans = sec_a.strip().lower()
                if clean_new == "" or clean_new_pass == "" or clean_ans == "":
                    st.warning("Please fill in all fields including your security answer.")
                else:
                    existing = supabase.table("users").select("*").eq("username", clean_new).execute()
                    if len(existing.data) > 0:
                        st.error("That username is already taken.")
                    else:
                        supabase.table("users").insert({
                            "username": clean_new,
                            "password": clean_new_pass,
                            "security_question": sec_q,
                            "security_answer": clean_ans
                        }).execute()
                        st.success("Account created! Switch to the Login tab.")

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
                            st.success("Password updated! Switch to the Login tab.")
                        else:
                            st.error("Incorrect security answer or empty password.")

# --- 3. MAIN SUPER-APP INTERFACE ---
else:
    me = st.session_state.logged_in_user

    # Check unread messages count for live Inbox badge
    unread_res = supabase.table("messages").select("id").eq("receiver", me).eq("is_read", False).execute().data
    unread_count = len(unread_res)
    inbox_label = f"💬 Inbox ({unread_count})" if unread_count > 0 else "💬 Inbox"

    # 6 Dedicated Navigation Buttons
    nav_cols = st.columns(6)
    pages = [
        ("For You", "🔥 Feed"),
        ("Following", "👥 Following"),
        ("Explore", "🔍 Search"),
        ("Create", "➕ Create"),
        ("Inbox", inbox_label),
        ("Profile", "👤 Profile"),
    ]
    for idx, (page_key, label) in enumerate(pages):
        btn_type = "primary" if st.session_state.active_page == page_key else "secondary"
        if nav_cols[idx].button(label, key=f"nav_{page_key}", type=btn_type, use_container_width=True):
            st.session_state.active_page = page_key
            st.rerun()

    st.divider()

    # Load database data
    all_users_data = supabase.table("users").select("username, bio, avatar_url, security_question").execute().data
    user_map = {u["username"]: u for u in all_users_data}
    all_usernames = list(user_map.keys())

    following_res = supabase.table("follows").select("following").eq("follower", me).execute()
    my_following_list = [row["following"] for row in following_res.data]

    all_posts = supabase.table("posts").select("*").order("id", desc=True).execute().data

    # Extract trending hashtags from all posts
    all_tags = []
    for p in all_posts:
        found_tags = re.findall(r"#\w+", (p.get("text") or "").lower())
        all_tags.extend(found_tags)
    trending_tags = Counter(all_tags).most_common(6)

    def format_caption_with_hashtags(text):
        # Highlight hashtags in TikTok cyan
        return re.sub(r"(#\w+)", r"<span style='color:#25F4EE; font-weight:bold;'>\1</span>", text)

    def render_post(post, prefix):
        post_id = post["id"]
        author = post["username"]
        author_info = user_map.get(author, {})
        avatar = author_info.get("avatar_url")

        with st.container(border=True):
            c_pic, c_name, c_act = st.columns([1, 4, 2])
            if avatar:
                c_pic.image(avatar, width=48)
            else:
                c_pic.markdown("## 👤")

            c_name.markdown(f"**@{author}**")
            c_name.caption(f"🕒 {post['time']}")

            if author == me:
                if c_act.button("🗑️ Delete", key=f"{prefix}_del_{post_id}", use_container_width=True):
                    supabase.table("posts").delete().eq("id", post_id).execute()
                    st.rerun()
            else:
                if author in my_following_list:
                    if c_act.button("✓ Following", key=f"{prefix}_unfollow_{post_id}", use_container_width=True):
                        supabase.table("follows").delete().eq("follower", me).eq("following", author).execute()
                        st.rerun()
                else:
                    if c_act.button("+ Follow", key=f"{prefix}_follow_{post_id}", type="primary", use_container_width=True):
                        supabase.table("follows").insert({"follower": me, "following": author}).execute()
                        st.rerun()

            media_url = post.get("media_url")
            if media_url:
                if media_url.lower().endswith((".mp4", ".mov", ".webm")):
                    st.video(media_url)
                else:
                    st.image(media_url, use_container_width=True)

            if post["text"]:
                st.markdown(format_caption_with_hashtags(post["text"]), unsafe_allow_html=True)

            act1, act2 = st.columns(2)
            if act1.button(f"❤️ {post['likes']} Likes", key=f"like_{prefix}_{post_id}", use_container_width=True):
                supabase.table("posts").update({"likes": post["likes"] + 1}).eq("id", post_id).execute()
                st.rerun()

            post_comments = post.get("comments") or []
            with act2.expander(f"💬 {len(post_comments)} Comments"):
                for comment in post_comments:
                    st.write(f"• {comment}")
                with st.form(f"comment_form_{prefix}_{post_id}", clear_on_submit=True):
                    reply = st.text_input("Write a comment...", placeholder="Add a comment...")
                    if st.form_submit_button("Post Comment", use_container_width=True):
                        if reply.strip():
                            updated = post_comments + [f"**@{me}**: {reply.strip()}"]
                            supabase.table("posts").update({"comments": updated}).eq("id", post_id).execute()
                            st.rerun()

    page = st.session_state.active_page

    # --- 1. FOR YOU FEED ---
    if page == "For You":
        for post in all_posts:
            render_post(post, "foryou")

    # --- 2. FOLLOWING FEED ---
    elif page == "Following":
        followed_posts = [p for p in all_posts if p["username"] in my_following_list]
        if len(followed_posts) == 0:
            st.info("You aren't following anyone with posts yet—tap **+ Follow** on creators in **🔥 Feed** or **🔍 Search**!")
        else:
            for post in followed_posts:
                render_post(post, "following")

    # --- 3. EXPLORE, TRENDING HASHTAGS & SEARCH ---
    elif page == "Explore":
        st.subheader("🔍 Explore Trending Hashtags & Creators")

        if trending_tags:
            st.markdown("#### 🔥 Trending Hashtags")
            tag_cols = st.columns(len(trending_tags))
            for i, (tag, count) in enumerate(trending_tags):
                if tag_cols[i].button(f"{tag} ({count})", key=f"tag_btn_{tag}", use_container_width=True):
                    st.session_state.selected_hashtag = tag
                    st.rerun()

        query = st.text_input(
            "Search by #hashtag, username, or keyword",
            value=st.session_state.selected_hashtag,
            placeholder="Type #SteveSocial, a username, or keyword..."
        )
        if st.session_state.selected_hashtag and st.button("✖ Clear Hashtag Filter"):
            st.session_state.selected_hashtag = ""
            st.rerun()

        st.markdown("#### 🌟 Creators on SteveSocial")
        matched_users = [u for u in all_users_data if query.lower() in u["username"].lower() or query.lower() in (u.get("bio") or "").lower()]
        for u in matched_users:
            uname = u["username"]
            with st.container(border=True):
                uc1, uc2, uc3 = st.columns([1, 4, 2])
                if u.get("avatar_url"):
                    uc1.image(u["avatar_url"], width=55)
                else:
                    uc1.markdown("# 👤")
                uc2.markdown(f"**@{uname}**")
                uc2.caption(u.get("bio") or "Hey there! I am on SteveSocial 🎵")
                if uname != me:
                    if uname in my_following_list:
                        if uc3.button("✓ Following", key=f"exp_unf_{uname}", use_container_width=True):
                            supabase.table("follows").delete().eq("follower", me).eq("following", uname).execute()
                            st.rerun()
                    else:
                        if uc3.button("+ Follow", key=f"exp_fol_{uname}", type="primary", use_container_width=True):
                            supabase.table("follows").insert({"follower": me, "following": uname}).execute()
                            st.rerun()


        if query.strip():
            st.markdown(f"#### 📝 Posts matching `{query}`")
            matched_posts = [p for p in all_posts if query.lower() in (p.get("text") or "").lower() or query.lower() in p["username"].lower()]
            if len(matched_posts) == 0:
                st.caption("No matching posts found.")
            else:
                for post in matched_posts:
                    render_post(post, "explore")

    # --- 4. CREATE POST ---
    elif page == "Create":
        st.subheader("➕ Create a New Post")
        with st.form("create_post_form", clear_on_submit=True):
            uploaded_file = st.file_uploader("1. Choose a Photo (JPG/PNG) or Video (MP4 under 50MB)", type=["mp4", "mov", "jpg", "jpeg", "png"])
            caption = st.text_area("2. Write your caption (use #hashtags!)", placeholder="Hello Tanzania! #SteveSocial #Mwanza")
            post_btn = st.form_submit_button("🚀 Publish Post", type="primary", use_container_width=True)

            if post_btn:
                if caption.strip() or uploaded_file is not None:
                    media_public_url = None
                    if uploaded_file is not None:
                        file_ext = uploaded_file.name.split(".")[-1]
                        file_name = f"{me}_{int(time.time())}.{file_ext}"
                        file_bytes = uploaded_file.read()
                        supabase.storage.from_("media").upload(file_name, file_bytes, {"content-type": uploaded_file.type})
                        media_public_url = supabase.storage.from_("media").get_public_url(file_name)

                    supabase.table("posts").insert({
                        "username": me,
                        "time": datetime.now().strftime("%I:%M %p"),
                        "text": caption.strip(),
                        "likes": 0,
                        "comments": [],
                        "media_url": media_public_url
                    }).execute()
                    st.session_state.active_page = "For You"
                    st.rerun()
                else:
                    st.warning("Please write a caption or choose a photo/video first.")
# --- 5. DIRECT MESSAGES (INBOX WITH READ RECEIPTS) ---
    elif page == "Inbox":
        st.subheader("💬 Direct Messages")
        other_users = [u for u in all_usernames if u != me]
        if len(other_users) == 0:
            st.info("No other users have joined yet—share your link so friends can chat with you!")
        else:
            chat_partner = st.selectbox("Choose who to chat with:", other_users, format_func=lambda x: f"@{x}")

            supabase.table("messages").update({"is_read": True}).eq("sender", chat_partner).eq("receiver", me).eq("is_read", False).execute()

            msgs_res = supabase.table("messages").select("*").or_(
                f"and(sender.eq.{me},receiver.eq.{chat_partner}),and(sender.eq.{chat_partner},receiver.eq.{me})"
            ).order("id", desc=False).execute().data

            with st.container(border=True):
                if len(msgs_res) == 0:
                    st.caption(f"No messages with @{chat_partner} yet. Type a message below! 👋")
                else:
                    for m in msgs_res:
                        if m["sender"] == me:
                            seen_mark = "✓✓" if m.get("is_read") else "✓"
                            st.markdown(f"<div style='text-align: right; background: #262626; padding: 10px; border-radius: 12px; margin: 6px 0;'><b>You</b> <small style='color:#AAA;'>({m['time']} {seen_mark})</small><br>{m['text']}</div>", unsafe_allow_html=True)
                        else:
                            st.markdown(f"<div style='text-align: left; background: #1A1A2E; padding: 10px; border-radius: 12px; margin: 6px 0;'><b>@{m['sender']}</b> <small style='color:#AAA;'>({m['time']})</small><br>{m['text']}</div>", unsafe_allow_html=True)

            with st.form("dm_form", clear_on_submit=True):
                dm_text = st.text_input("Type your message:", placeholder=f"Message @{chat_partner}...")
                c_send, c_ref = st.columns([3, 1])
                if c_send.form_submit_button("Send Message 💬", type="primary", use_container_width=True):
                    if dm_text.strip():
                        supabase.table("messages").insert({
                            "sender": me,
                            "receiver": chat_partner,
                            "text": dm_text.strip(),
                            "time": datetime.now().strftime("%I:%M %p"),
                            "is_read": False
                        }).execute()
                        st.rerun()
                if c_ref.form_submit_button("🔄 Refresh", use_container_width=True):
                    st.rerun()

    # --- 6. USER PROFILE ---
    elif page == "Profile":
        my_info = user_map.get(me, {})
        p_col1, p_col2 = st.columns([1, 3])
        if my_info.get("avatar_url"):
            p_col1.image(my_info["avatar_url"], width=90)
        else:
            p_col1.markdown("# 👤")
        p_col2.markdown(f"## @{me}")
        p_col2.write(my_info.get("bio") or "Hey there! I am on SteveSocial 🎵")

        my_posts = [p for p in all_posts if p["username"] == me]
        total_likes = sum(p["likes"] for p in my_posts)
        followers_res = supabase.table("follows").select("follower").eq("following", me).execute()
        my_followers_list = [row["follower"] for row in followers_res.data]

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Followers", len(my_followers_list))
        m2.metric("Following", len(my_following_list))
        m3.metric("Posts", len(my_posts))
        m4.metric("Likes", total_likes)

        st.subheader("✏️ Edit Profile Picture, Bio & Security")
        with st.form("edit_profile_form"):
            new_avatar = st.file_uploader("Upload Profile Picture (JPG/PNG)", type=["jpg", "jpeg", "png"])
            new_bio = st.text_input("Your Bio", value=my_info.get("bio") or "")
            new_sec_q = st.selectbox("Security Question", [
                "What is your favorite city?",
                "What is your favorite football team?",
                "What was your first school's name?"
            ])
            new_sec_a = st.text_input("New Security Answer (leave blank to keep current)")
            if st.form_submit_button("Save Profile", type="primary", use_container_width=True):
                update_data = {"bio": new_bio.strip(), "security_question": new_sec_q}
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

        with st.expander("👀 View Followers & Following Lists"):
            col_f1, col_f2 = st.columns(2)
            col_f1.write("**Followers:**")
            for f in my_followers_list:
                col_f1.write(f"• @{f}")
            col_f2.write("**Following:**")
            for f in my_following_list:
                col_f2.write(f"• @{f}")

        st.divider()
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.logged_in_user = None
            st.rerun()

st.divider()
st.caption("Created by **Steve Ngowi** 🇹🇿")
