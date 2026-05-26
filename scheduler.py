import schedule
import time
import subprocess

def run_orvella():

    print("Running Orvella automation...")

    subprocess.run(
        ["python", "orvella_agent.py"]
    )

# DAILY TIME
schedule.every().day.at("11:00").do(run_orvella)

print("Scheduler started...")

while True:

    schedule.run_pending()

    time.sleep(30)