import os
from time import sleep

from garminconnect import Garmin

client = Garmin(
    os.getenv("GARMIN_EMAIL"),
    os.getenv("GARMIN_PASSWORD"),
    prompt_mfa=lambda: input("MFA code: "),
)
client.login("~/.garminconnect")

assert os.path.exists("garmin_urls.txt"), "garmin_urls.txt not found"
with open("garmin_urls.txt", "r") as f:
    urls = f.readlines()

os.makedirs("gpx", exist_ok=True)

for url in urls:
    # https://connect.garmin.com/app/activity/23653218342
    activity_id = url.split("/")[-1].strip()
    print(f"Downloading activity {activity_id}...")

    activity = client.get_activity(activity_id)
    content = client.download_activity(activity_id, client.ActivityDownloadFormat.GPX)

    activity_date = activity["summaryDTO"]["startTimeLocal"].split("T")[0].replace("-", "")
    filename = f"{activity_date}_iago_{activity_id}.gpx"

    if content:
        with open(os.path.join("gpx", filename), "wb") as f:
            f.write(content)
    else:
        print(f"  ❌ No content available for activity {activity_id}.")

    sleep(2)
