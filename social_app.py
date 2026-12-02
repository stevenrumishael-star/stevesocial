import streamlit as st
from supabase import create_client
from datetime import datetime

st.set_page_config(page_title="SteveSocial", page_icon="💬")

# --- 1. CONNECT TO SUPABASE DATABASE ---
@st.cache_resource
def init_supabase():
    url = "https://ywljisbwkcpryjuncnbe.supabase.co"
    key = "sb_publishable_KKAJHL2CYzhFXE2DbVCMww_WqgxJKfm"
    return create_client(url, key)


supabase = init_supabase()

if "logged_in_user" not in st.session_state:
    st.session_state.logged_in_user = None

# --- 2. LOGIN & SIGN-UP SCREEN ---
if st.session_state.logged_in_user is None:
    st.title("💬 Welcome to SteveSocial")
    tab1, tab2 = st.tabs(["Login", "Create Account"])

    with tab1:
        login_user = st.text_input("Username", key="login_user")
        login_pass = st.text_input("Password", type="password", key="login_pass")
        if st.button("Login", type="primary"):
            clean_user = login_user.strip().lower()
            clean_pass = login_pass.strip()
            res = supabase.table("users").select("*").eq("username", clean_user).eq("password", clean_pass).execute()
            if len(res.data) > 0:
                st.session_state.logged_in_user = clean_user
                st.rerun()
            else:
                st.error("Wrong username or password.")

    with tab2:
        new_user = st.text_input("Choose a Username", key="new_user")
        new_pass = st.text_input("Choose a Password", type="password", key="new_pass")
        if st.button("Sign Up"):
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
                    st.success("Account created! Switch to the Login tab to enter.")

# --- 3. MAIN SOCIAL FEED (SYNCED ACROSS ALL PHONES) ---
else:
    col_title, col_logout = st.columns([4, 1])
    col_title.title(f"💬 Hi, @{st.session_state.logged_in_user}")
    if col_logout.button("Logout"):
        st.session_state.logged_in_user = None
        st.rerun()

    # Create a new post in Supabase
    with st.container(border=True):
        post_text = st.text_area("What's on your mind?", placeholder="Share something with friends...")
        if st.button("Post Update", type="primary"):
            if post_text.strip():
                supabase.table("posts").insert({
                    "username": st.session_state.logged_in_user,
                    "time": datetime.now().strftime("%I:%M %p"),
                    "text": post_text.strip(),
                    "likes": 0,
                    "comments": []
                }).execute()
                st.rerun()

    st.divider()

    # Fetch all posts from Supabase (newest first)
    posts_res = supabase.table("posts").select("*").order("id", desc=True).execute()

    for post in posts_res.data:
        post_id = post["id"]
        with st.container(border=True):
            st.markdown(f"**@{post['username']}** • *{post['time']}*")
            st.write(post["text"])

            # Like button (updates Supabase)
            if st.button(f"❤️ {post['likes']}", key=f"like_{post_id}"):
                supabase.table("posts").update({"likes": post["likes"] + 1}).eq("id", post_id).execute()
                st.rerun()

            # Comments section (updates Supabase)
            post_comments = post.get("comments") or []
            with st.expander(f"💬 Comments ({len(post_comments)})"):
                for comment in post_comments:
                    st.write(f"- {comment}")
                reply = st.text_input("Write a comment...", key=f"reply_{post_id}")
                if st.button("Reply", key=f"btn_reply_{post_id}"):
                    if reply.strip():
                        updated_comments = post_comments + [f"{st.session_state.logged_in_user}: {reply.strip()}"]
                        supabase.table("posts").update({"comments": updated_comments}).eq("id", post_id).execute()
                        st.rerun()
