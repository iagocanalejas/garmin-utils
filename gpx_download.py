import os
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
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


def _get_xml_tree(target_activity_id, name, timedate):
    # 1. Fetch details payload
    details = client.connectapi(f"/activity-service/activity/{target_activity_id}/details")

    # 2. Dynamically map metric keys to their array indexes
    descriptors = details.get("metricDescriptors", [])
    key_indices = {d["key"]: d["metricsIndex"] for d in descriptors}

    idx_lat = key_indices.get("directLatitude")
    idx_lon = key_indices.get("directLongitude")
    idx_ele = key_indices.get("directElevation")
    idx_time = key_indices.get("directTimestamp")
    idx_hr = key_indices.get("directHeartRate")
    idx_cad = key_indices.get("directCadence")

    # 3. Setup XML Namespaces
    NS3_URI = "http://www.garmin.com/xmlschemas/TrackPointExtension/v3"
    ET.register_namespace("", "http://www.topografix.com/GPX/1/1")

    gpx = ET.Element(
        "gpx",
        {
            "version": "1.1",
            "creator": "Garmin Connect",
            "xmlns": "http://www.topografix.com/GPX/1/1",
            "xmlns:ns3": NS3_URI,
            "xmlns:xsi": "http://www.w3.org/2001/XMLSchema-instance",
            "xsi:schemaLocation": (
                "http://www.topografix.com/GPX/1/1"
                " http://www.topografix.com/GPX/1/1/gpx.xsd"
                f" {NS3_URI}"
                " http://www.garmin.com/xmlschemas/TrackPointExtensionv3.xsd"
            ),
        },
    )

    trk = ET.SubElement(gpx, "trk")
    trkseg = ET.SubElement(trk, "trkseg")

    # 4. Loop through trackpoints
    for item in details.get("activityDetailMetrics", []):
        metrics = item.get("metrics", [])

        # Skip if missing coordinates
        if idx_lat is None or idx_lon is None:
            continue

        lat = metrics[idx_lat] if idx_lat < len(metrics) else None
        lon = metrics[idx_lon] if idx_lon < len(metrics) else None

        if lat is None or lon is None:
            continue

        trkpt = ET.SubElement(trkseg, "trkpt", {"lat": str(lat), "lon": str(lon)})

        # Elevation
        if idx_ele is not None and idx_ele < len(metrics) and metrics[idx_ele] is not None:
            ele = ET.SubElement(trkpt, "ele")
            ele.text = str(metrics[idx_ele])

        # Time (Convert Epoch ms -> ISO 8601 string)
        if idx_time is not None and idx_time < len(metrics) and metrics[idx_time] is not None:
            time_ms = metrics[idx_time]
            dt = datetime.fromtimestamp(time_ms / 1000.0, tz=timezone.utc)
            time_elem = ET.SubElement(trkpt, "time")
            time_elem.text = dt.strftime("%Y-%m-%dT%H:%M:%S.000Z")

        # Extensions (Heart Rate & Cadence)
        has_hr = idx_hr is not None and idx_hr < len(metrics) and metrics[idx_hr] is not None
        has_cad = idx_cad is not None and idx_cad < len(metrics) and metrics[idx_cad] is not None

        if has_hr or has_cad:
            ext = ET.SubElement(trkpt, "extensions")
            tp_ext = ET.SubElement(ext, f"{{{NS3_URI}}}TrackPointExtension")

            if has_hr:
                hr_elem = ET.SubElement(tp_ext, f"{{{NS3_URI}}}hr")
                hr_elem.text = str(int(metrics[idx_hr]))

            if has_cad:
                cad_elem = ET.SubElement(tp_ext, f"{{{NS3_URI}}}cad")
                cad_elem.text = str(int(metrics[idx_cad]))

    # Add metadata
    metadata = ET.SubElement(gpx, "metadata")
    ttime = ET.SubElement(metadata, "time")
    ttime.text = timedate
    et_name = ET.SubElement(trk, "name")
    et_name.text = name

    # 5. Format and Save XML
    tree = ET.ElementTree(gpx)
    ET.indent(tree, space="  ", level=0)  # Formats with indentation (Python 3.9+)

    return tree


for url in urls:
    # https://connect.garmin.com/app/activity/23653218342
    activity_id = url.split("/")[-1].strip()
    print(f"Downloading activity {activity_id}...")

    activity = client.get_activity(activity_id)

    tree = _get_xml_tree(activity_id, activity["activityName"], activity["metadataDTO"]["uploadedDate"])

    activity_date = activity["summaryDTO"]["startTimeLocal"].split("T")[0].replace("-", "")
    filename = os.path.join("gpx", f"{activity_date}_adri_{activity_id}.gpx")

    with open(filename, "wb") as f:
        tree.write(f, encoding="utf-8", xml_declaration=True)

    sleep(2)
