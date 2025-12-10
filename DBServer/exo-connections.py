# create_exo_project.py
import os
import subprocess
from dotenv import load_dotenv

# -------------------------------
# 1️⃣ Load environment variables from .env if exists
# -------------------------------
load_dotenv()

# -------------------------------
# 2️⃣ Use your DB variable
# -------------------------------
db_cred = os.getenv("DATABASE_CREDENTIALS")

# -------------------------------
# 3️⃣ Create Exograph project (run only once)
# -------------------------------
exo_project_name = "my-exo-app"
os.environ["DATABASE_URL"] = db_cred

if not os.path.exists(exo_project_name):
    print(f"Creating Exograph project: {exo_project_name} ...")
    results = subprocess.run(
        ["exo", "new", exo_project_name, "--from-database"],
        cwd= r"D:\VS_Codes\DataScience\Projects\SearchAgent\DBServer",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
else:
    print(f"Exograph project '{exo_project_name}' already exists, skipping creation.")

print("STDOUT:\n", results.stdout)
print("STDERR:\n", results.stderr)
