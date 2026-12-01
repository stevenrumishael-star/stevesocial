import streamlit as st
from datetime import datetime

st.set_page_config(page_title="SteveSocial", page_icon="💬")

# --- 1. INITIALIZE MEMORY (USERS & POSTS) ---
if "users" not in st.session_state:
    st.session_state.users = {"steve": "1234"}

if "logged_in_user" not in st.session_state:
    st.session_state.logged_in_user = None

if "posts" not in st.session_state:
    st.session_state.posts = [
        {
            "user": "steve",
            "time": "10:30 AM",
            "text": "Welcome to SteveSocial! 🚀",
            "likes": 2,
            "comments": ["amina: Congrats Steve! 🔥"]
        }
    ]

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
            # Match regardless of capitalization in memory
            matched = False
            for saved_user, saved_pass in st.session_state.users.items():
                if saved_user.strip().lower() == clean_user and saved_pass == clean_pass:
                    st.session_state.logged_in_user = clean_user
                    matched = True
                    break
            if matched:
                st.rerun()
            else:
                st.error(f"Login failed for '{clean_user}'. Available users: {list(st.session_state.users.keys())}")

    with tab2:
        new_user = st.text_input("Choose a Username", key="new_user")
        new_pass = st.text_input("Choose a Password", type="password", key="new_pass")
        if st.button("Sign Up"):
            clean_new = new_user.strip().lower()
            if clean_new == "" or new_pass.strip() == "":
                st.warning("Please fill in both fields.")
            elif clean_new in [u.lower() for u in st.session_state.users]:
                st.error("That username is already taken.")
            else:
                st.session_state.users[clean_new] = new_pass.strip()
                st.success("Account created! Switch to the Login tab to enter.")

    st.divider()
    if st.button("🔄 Reset App Memory"):
        st.session_state.clear()
        st.rerun()

# --- 3. MAIN SOCIAL FEED (ONLY VISIBLE WHEN LOGGED IN) ---
else:
    col_title, col_logout = st.columns([4, 1])
    col_title.title(f"💬 Hi, @{st.session_state.logged_in_user}")
    if col_logout.button("Logout"):
        st.session_state.logged_in_user = None
        st.rerun()

    # Create a new post
    with st.container(border=True):
        post_text = st.text_area("What's on your mind?", placeholder="Share something with friends...")
        if st.button("Post Update", type="primary"):
            if post_text.strip():
                st.session_state.posts.insert(0, {
                    "user": st.session_state.logged_in_user,
                    "time": datetime.now().strftime("%I:%M %p"),
                    "text": post_text.strip(),
                    "likes": 0,
                    "comments": []
                })
                st.rerun()

    st.divider()

    # Display Feed Cards
    for i, post in enumerate(st.session_state.posts):
        with st.container(border=True):
            st.markdown(f"**@{post['user']}** • *{post['time']}*")
            st.write(post["text"])

            if st.button(f"❤️ {post['likes']}", key=f"like_{i}"):
                st.session_state.posts[i]["likes"] += 1
                st.rerun()

            post_comments = post.get("comments", [])
            with st.expander(f"💬 Comments ({len(post_comments)})"):
                for comment in post_comments:
                    st.write(f"- {comment}")
                reply = st.text_input("Write a comment...", key=f"reply_{i}")
                if st.button("Reply", key=f"btn_reply_{i}"):
                    if reply.strip():
                        if "comments" not in st.session_state.posts[i]:
                            st.session_state.posts[i]["comments"] = []
                        st.session_state.posts[i]["comments"].append(
                            f"{st.session_state.logged_in_user}: {reply.strip()}"
                        )
                        st.rerun()
