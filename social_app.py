import streamlit as st
from supabase import create_client
from datetime import datetime
import time

st.set_page_config(page_title="SteveSocial", page_icon="🎵", layout="centered")

# --- TIKTOK-STYLE DARK THEME & CUSTOM CSS ---
st.markdown("""
<style>
    /* Dark TikTok background */
    .stApp {
        background-color: #000000;
        color: #FFFFFF;
    }
    /* TikTok Neon Cyan/Pink Accent Buttons */
    div.stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #25F4EE 0%, #FE2C55 100%);
        color: #FFFFFF;
        border: none;
        font-weight: bold;
        border-radius: 8px;
    }
    /* Vertical Feed Card Styling */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #121212;
        border: 1px solid #2A2A2A;
        border-radius: 16px;
        padding: 10px;
    }
    /* Hide default Streamlit top header for full-screen mobile feel */
    header[data-testid="stHeader"] {
        background-color: rgba(0,0,0,0);
    }
 border-radius: 16px;
        padding: 10px;
    }
    /* Dark input & caption boxes with crisp white text */
    input, textarea, div[data-baseweb="input"], div[data-baseweb="textarea"] {
        background-color: #1E1E1E !important;
        color: #FFFFFF !important;
    }
    /* Dark secondary buttons (Likes) */
    div.stButton > button[kind="secondary"] {
        background-color: #262626 !important;
        color: #FFFFFF !important;
        border: 1px solid #3A3A3A !important;
    }
    /* Hide default Streamlit top header for full-screen mobile feel */
    header[data-testid="stHeader"] {
        background-color: rgba(0,0,0,0);
    }
</style>
   
</style>
""", unsafe_allow_html=True)

# --- 1. CONNECT TO SUPABASE ---
@st.cache_resource
def init_supabase():
    url = "https://ywljisbwkcpryjuncnbe.supabase.co"
    key = "sb_publishable_KKAJHL2CYzhFXE2DbVCMww_WqgxJKfm"
    return create_client(url, key)

supabase = init_supabase()

if "logged_in_user" not in st.session_state:
    st.session_state.logged_in_user = None

# --- 2. LOGIN & SIGN-UP SCREEN (MOBILE-FRIENDLY FORMS) ---
if st.session_state.logged_in_user is None:
    st.markdown("<h1 style='text-align: center;'>🎵 SteveSocial</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #888;'>Watch, Share & Connect</p>", unsafe_allow_html=True)
    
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

# --- 3. MAIN TIKTOK-STYLE INTERFACE ---
else:
    # Top Navigation Tabs (For You Feed, Create Post, Profile)
    nav_feed, nav_create, nav_profile = st.tabs(["🔥 For You", "➕ Create", "👤 Profile"])

    # --- TAB 1: FOR YOU FEED ---
    with nav_feed:
        posts_res = supabase.table("posts").select("*").order("id", desc=True).execute()

        for post in posts_res.data:
            post_id = post["id"]
            with st.container(border=True):
                # Creator Header + Delete Button (if own post)
                c1, c2 = st.columns([4, 1])
                c1.markdown(f"### @{post['username']}")
                c1.caption(f"🕒 {post['time']}")
                if post["username"] == st.session_state.logged_in_user:
                    if c2.button("🗑️", key=f"del_{post_id}", help="Delete post"):
                        supabase.table("posts").delete().eq("id", post_id).execute()
                        st.rerun()

                # Show Video or Photo if attached
                media_url = post.get("media_url")
                if media_url:
                    if media_url.lower().endswith((".mp4", ".mov", ".webm")):
                        st.video(media_url)
                    else:
                        st.image(media_url, use_container_width=True)

                # Caption
                st.write(post["text"])

                # TikTok Action Bar (Likes & Comments)
                act1, act2 = st.columns(2)
                if act1.button(f"❤️ {post['likes']} Likes", key=f"like_{post_id}", use_container_width=True):
                    supabase.table("posts").update({"likes": post["likes"] + 1}).eq("id", post_id).execute()
                    st.rerun()

                post_comments = post.get("comments") or []
                with act2.expander(f"💬 {len(post_comments)} Comments"):
                    for comment in post_comments:
                        st.write(f"• {comment}")
                    with st.form(f"comment_form_{post_id}", clear_on_submit=True):
                        reply = st.text_input("Add a comment...", label_visibility="collapsed", placeholder="Add a comment...")
                        if st.form_submit_button("Post", use_container_width=True):
                            if reply.strip():
                                updated = post_comments + [f"**@{st.session_state.logged_in_user}**: {reply.strip()}"]
                                supabase.table("posts").update({"comments": updated}).eq("id", post_id).execute()
                                st.rerun()

    # --- TAB 2: CREATE VIDEO / PHOTO / TEXT POST ---
    with nav_create:
        st.subheader("➕ Post to SteveSocial")
        with st.form("create_post_form", clear_on_submit=True):
            uploaded_file = st.file_uploader("Upload a short video (MP4) or photo (JPG/PNG)", type=["mp4", "mov", "jpg", "jpeg", "png"])
            caption = st.text_area("Write a caption...", placeholder="Say something catchy... #SteveSocial")
            post_btn = st.form_submit_button("🚀 Publish Post", type="primary", use_container_width=True)

            if post_btn:
                if caption.strip() or uploaded_file is not None:
                    media_public_url = None
                    if uploaded_file is not None:
                        file_ext = uploaded_file.name.split(".")[-1]
                        file_name = f"{st.session_state.logged_in_user}_{int(time.time())}.{file_ext}"
                        file_bytes = uploaded_file.read()
                        supabase.storage.from_("media").upload(file_name, file_bytes, {"content-type": uploaded_file.type})
                        media_public_url = supabase.storage.from_("media").get_public_url(file_name)

                    supabase.table("posts").insert({
                        "username": st.session_state.logged_in_user,
                        "time": datetime.now().strftime("%I:%M %p"),
                        "text": caption.strip(),
                        "likes": 0,
                        "comments": [],
                        "media_url": media_public_url
                    }).execute()
                    st.success("Published! Switch to the 🔥 For You tab to view it.")
                    st.rerun()
                else:
                    st.warning("Please write a caption or upload a photo/video.")

    # --- TAB 3: USER PROFILE ---
    with nav_profile:
        st.markdown(f"## 👤 @{st.session_state.logged_in_user}")
        my_posts = supabase.table("posts").select("*").eq("username", st.session_state.logged_in_user).execute()
        total_likes = sum(p["likes"] for p in my_posts.data)

        m1, m2 = st.columns(2)
        m1.metric("Posts", len(my_posts.data))
        m2.metric("Total Likes", total_likes)

        st.divider()
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.logged_in_user = None
            st.rerun()

st.divider()
st.caption("Created by **Steve Ngowi** 🇹🇿")
