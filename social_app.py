import streamlit as st
from supabase import create_client, ClientOptions
from datetime import datetime
import time

st.set_page_config(page_title="SteveSocial", page_icon="🎵", layout="centered")

# --- HIGH-CONTRAST TIKTOK DARK THEME CSS ---
st.markdown("""
<style>
    .stApp {
        background-color: #000000;
        color: #FFFFFF;
    }
    /* Make all labels and text crisp white */
    label, p, span, div {
        color: #FFFFFF;
    }
    /* Primary Neon Gradient Buttons */
    div.stButton > button[kind="primary"], div.stFormSubmitButton > button[kind="primary"] {
        background: linear-gradient(90deg, #25F4EE 0%, #FE2C55 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        font-weight: bold !important;
        border-radius: 10px !important;
    }
    /* Secondary Dark Buttons */
    div.stButton > button[kind="secondary"], div.stFormSubmitButton > button[kind="secondary"] {
        background-color: #1F1F1F !important;
        color: #FFFFFF !important;
        border: 1px solid #444444 !important;
        border-radius: 10px !important;
    }
    /* Visible Card & Form Borders */
    div[data-testid="stVerticalBlockBorderWrapper"], div[data-testid="stForm"] {
        background-color: #121212 !important;
        border: 1px solid #333333 !important;
        border-radius: 16px !important;
        padding: 14px !important;
    }
    /* Visible Text Inputs, Textareas, Selectboxes & File Uploader */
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

# --- 2. LOGIN & SIGN-UP SCREEN ---
if st.session_state.logged_in_user is None:
    st.markdown("<h1 style='text-align: center;'>🎵 SteveSocial</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #AAAAAA;'>Watch, Share, Explore & Chat</p>", unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["🔑 Login", "✨ Create Account"])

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
            signed_up = st.form_submit_button("Sign Up", type="primary", use_container_width=True)
            if signed_up:
                clean_new = new_user.strip().lower()
                clean_new_pass = new_pass.strip()
                if clean_new == "" or clean_new_pass == "":
                    st.warning("Please fill in both fields.")
                else:
                    existing = supabase.table("users").select("*").eq("username", clean_new).execute()
                    if len(existing.data) > 0:
                        st.error("That username is already taken.")
                    else:
                        supabase.table("users").insert({"username": clean_new, "password": clean_new_pass}).execute()
                        st.success("Account created! Switch to the Login tab.")

# --- 3. MAIN SUPER-APP INTERFACE ---
else:
    me = st.session_state.logged_in_user

    # 6 Dedicated Navigation Buttons (Highlights active page in neon gradient)
    nav_cols = st.columns(6)
    pages = [
        ("For You", "🔥 Feed"),
        ("Following", "👥 Following"),
        ("Explore", "🔍 Search"),
        ("Create", "➕ Create"),
        ("Inbox", "💬 Inbox"),
        ("Profile", "👤 Profile"),
    ]
    for idx, (page_key, label) in enumerate(pages):
        btn_type = "primary" if st.session_state.active_page == page_key else "secondary"
        if nav_cols[idx].button(label, key=f"nav_{page_key}", type=btn_type, use_container_width=True):
            st.session_state.active_page = page_key
            st.rerun()

    st.divider()

    # Load database data
    all_users_data = supabase.table("users").select("username, bio, avatar_url").execute().data
    user_map = {u["username"]: u for u in all_users_data}
    all_usernames = list(user_map.keys())

    following_res = supabase.table("follows").select("following").eq("follower", me).execute()
    my_following_list = [row["following"] for row in following_res.data]

    all_posts = supabase.table("posts").select("*").order("id", desc=True).execute().data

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
                st.write(post["text"])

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

    # --- 3. EXPLORE & SEARCH ---
    elif page == "Explore":
        st.subheader("🔍 Search Creators & Posts")
        query = st.text_input("Search by username or keyword", placeholder="Type a username or caption word...")

        st.markdown("#### 🌟 Creators on SteveSocial")
        matched_users = [u for u in all_users_data if query.lower() in u["username"].lower() or query.lower() in (u.get("bio") or "").lower()]
        for u in matched_users:
            uname = u["username"]
            with st.container(border=True):
                uc1, uc2, uc3 = st.columns([1, 4, 2])
                if u.get("avatar_url"):
                    uc1.image(u["avatar_url"], width=55)
                else:
