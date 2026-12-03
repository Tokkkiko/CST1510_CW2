"""
SECRETS AND DEPLOYMENT
=========================
Not code to run - this is what changes when your app moves from your laptop
to a real, public URL.
Run:  python 02_secrets_and_deployment.py
"""

# --- 1. Streamlit's own secrets manager -----------------------------
# Same idea as Week 9's os.environ, Streamlit-flavoured.
#
#   .streamlit/secrets.toml   (never committed - add it to .gitignore)
#       AI_API_KEY = "sk-..."
#
#   In your app:
#       import streamlit as st
#       api_key = st.secrets["AI_API_KEY"]
#
# On Streamlit Community Cloud, you paste secrets into the app's settings
# in the browser - not into the repository, ever.


# --- 2. Deploying to Streamlit Community Cloud, the real steps -----------
DEPLOY_STEPS = [
    "1. Push your project to a public (or Cloud-connected) GitHub repository",
    "2. Add a requirements.txt listing every library you import",
    "3. Add .streamlit/secrets.toml and *.db to .gitignore",
    "4. Go to share.streamlit.io and connect the repository",
    "5. You get a public URL - anyone can open it in a browser",
]
for step in DEPLOY_STEPS:
    print(step)


# --- 3. requirements.txt - what the cloud needs to install ------------

REQUIREMENTS_EXAMPLE = """\
streamlit
pandas
requests
bcrypt
"""
print(REQUIREMENTS_EXAMPLE)
# Without this file, the deployed app will not start - it has no idea
# which libraries your code needs.


# --- 4. Common deployment mistakes -----------------------------------
MISTAKES = {
    "running with 'python app.py'": "must be 'streamlit run app.py'",
    "committing a .db file with real user data": "add *.db to .gitignore first",
    "hard-coding an API key 'just for now'": "use st.secrets, from the start",
    "forgetting requirements.txt": "the cloud app will fail to even start",
}
for mistake, fix in MISTAKES.items():
    print(f"{mistake:<45} -> {fix}")


# --- TRY IT ------------------------------------------------------------------
# 1. Write a requirements.txt for your own project, listing every library
#    you actually import.
# 2. Write a .streamlit/secrets.toml locally (not committed) for one secret
#    your project needs.
# 3. Explain, in one sentence, why secrets go in the cloud dashboard, not
#    in a file inside the repository, once you deploy.
