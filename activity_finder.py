import os
from datetime import datetime
from time import sleep

from garminconnect import Garmin

client = Garmin(
    os.getenv("GARMIN_EMAIL"),
    os.getenv("GARMIN_PASSWORD"),
    prompt_mfa=lambda: input("MFA code: "),
)
client.login("~/.garminconnect")


STEP = 100
start = 1
with open("gabri_garmin_urls.txt", "w") as f:
    while True:
        # response = client.connectapi(f"/activitylist-service/activities/Adrienone?start={start}&limit={STEP}")
        response = client.connectapi(
            f"/activitylist-service/activities/be766527-5025-403a-a2c5-6f20951a87be?start={start}&limit={STEP}"
        )
        activities = response.get("activityList", [])
        print(f"Found {len(activities)} activities")

        if not activities:
            break

        for activity in activities:
            start_time = datetime.strptime(activity["startTimeLocal"], "%Y-%m-%d %H:%M:%S")
            distance = activity.get("distance", 0)
            duration = activity.get("movingDuration", 0)
            if (
                "running" not in activity["activityType"]["typeKey"]
                and "indoor" not in activity["activityType"]["typeKey"]
                and "trainerilla" not in activity["activityName"].lower()
                and "traiñeiri" not in activity["activityName"].lower()
                and "bateis" not in activity["activityName"].lower()
                and "batel" not in activity["activityName"].lower()
                and "territorial" not in activity["activityName"].lower()
                and start_time.weekday() > 5  # weekend
                and distance > 5400
                and distance < 6000
                and duration > 1140
                and duration < 1440
            ):
                f.write(f"https://connect.garmin.com/modern/activity/{activity['activityId']}\n")

        start += STEP
        sleep(2)
