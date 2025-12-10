# run_exograph_and_query.py
import subprocess, os, time, requests, signal
from dotenv import load_dotenv

# load the .env file
load_dotenv()

class ExographServer:

    db_url = os.getenv("DATABASE_CREDENTIALS")
    exo_port = os.getenv("EXOGRAPH_PORT")
    graphql_url = os.getenv("GRAPHQL_API_ENDPOINT")

    def __init__(self,
                 project_dir="my-exo-app"):
        
        self.database_url = self.db_url
        self.port = str(self.exo_port)
        self.project_dir = project_dir
        self.proc = None
        self.graphql_url = self.graphql_url

    def start(self):
        if self.proc:
            print("Exograph already running.")
            return

        env = os.environ.copy()
        env["DATABASE_CREDENTIALS"] = self.database_url
        env["EXOGRAPH_PORT"] = self.port
        self.project_dir = r"D:\VS_Codes\DataScience\Projects\SearchAgent\DBServer\my-exo-app"


        # Start Exograph inside project directory
        self.proc = subprocess.Popen(
            ["exo", "dev", "--port", self.port],
            env=env,
            cwd=self.project_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        print(f"Starting Exograph (PID: {self.proc.pid})...")

        if not self._wait_until_ready():
            print("\nExograph did not start properly. Printing logs:\n")
            if self.proc:
                try:
                    out, err = self.proc.communicate(timeout=5)
                    print("=== STDOUT ===")
                    print(out or "(empty)")
                    print("\n=== STDERR ===")
                    print(err or "(empty)")
                except Exception as e:
                    print("Error reading logs:", e)
            raise RuntimeError("Exograph did not start properly")

        print(f"Exograph is ready at {self.graphql_url}")

    def _wait_until_ready(self, timeout=30):
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                r = requests.get(self.graphql_url, timeout=1)
                if r.status_code in (200, 400):
                    return True
            except:
                pass
            time.sleep(0.5)
        return False

    def stop(self):
        if not self.proc:
            print("Exograph not running.")
            return

        print("Shutting down Exograph...")
        self.proc.send_signal(signal.SIGINT)

        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            print("Force killing Exograph...")
            self.proc.kill()

        print("Exograph stopped.")
        self.proc = None


if __name__ == "__main__":
    server = ExographServer()
    server.start()
    input("Press ENTER to stop server...")
    server.stop()
