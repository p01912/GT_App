import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests
from requests.auth import HTTPBasicAuth

import logging

logger = logging.getLogger(__name__)

BASE_URL = "https://pivision.uniper.energy/piwebapi/"
PI_SERVER = "PICENT"
APP_DIR = Path(__file__).resolve().parent.parent


TAGS = {
    "U7_CT101": "UK_GRA_71MBM21CT101_XQ60",
    "U7_CT102": "UK_GRA_71MBM21CT102_XQ60",
    "U7_CT103": "UK_GRA_71MBM21CT103_XQ60",
    "U7_CT104": "UK_GRA_71MBM21CT104_XQ60",

    "U7_CT205": "UK_GRA_71MBM21CT205_XQ60",
    "U7_CT206": "UK_GRA_71MBM21CT206_XQ60",
    "U7_CT207": "UK_GRA_71MBM21CT207_XQ60",
    "U7_CT208": "UK_GRA_71MBM21CT208_XQ60",

    "U7_CT309": "UK_GRA_71MBM21CT309_XQ60",
    "U7_CT310": "UK_GRA_71MBM21CT310_XQ60",
    "U7_CT311": "UK_GRA_71MBM21CT311_XQ60",
    "U7_CT312": "UK_GRA_71MBM21CT312_XQ60",

    "U7_CT413": "UK_GRA_71MBM21CT413_XQ60",
    "U7_CT414": "UK_GRA_71MBM21CT414_XQ60",
    "U7_CT415": "UK_GRA_71MBM21CT415_XQ60",
    "U7_CT416": "UK_GRA_71MBM21CT416_XQ60",

    "U7_CT517": "UK_GRA_71MBM21CT517_XQ60",
    "U7_CT518": "UK_GRA_71MBM21CT518_XQ60",
    "U7_CT519": "UK_GRA_71MBM21CT519_XQ60",
    "U7_CT520": "UK_GRA_71MBM21CT520_XQ60",

    "U7_CT621": "UK_GRA_71MBM21CT621_XQ60",
    "U7_CT622": "UK_GRA_71MBM21CT622_XQ60",
    "U7_CT623": "UK_GRA_71MBM21CT623_XQ60",
    "U7_CT624": "UK_GRA_71MBM21CT624_XQ60",


    "U6_CT101": "UK_GRA_61MBM21CT101_XQ60",
    "U6_CT102": "UK_GRA_61MBM21CT102_XQ60",
    "U6_CT103": "UK_GRA_61MBM21CT103_XQ60",
    "U6_CT104": "UK_GRA_61MBM21CT104_XQ60",
    
    "U6_CT205": "UK_GRA_61MBM21CT205_XQ60",
    "U6_CT206": "UK_GRA_61MBM21CT206_XQ60",
    "U6_CT207": "UK_GRA_61MBM21CT207_XQ60",
    "U6_CT208": "UK_GRA_61MBM21CT208_XQ60",
    
    "U6_CT309": "UK_GRA_61MBM21CT309_XQ60",
    "U6_CT310": "UK_GRA_61MBM21CT310_XQ60",
    "U6_CT311": "UK_GRA_61MBM21CT311_XQ60",
    "U6_CT312": "UK_GRA_61MBM21CT312_XQ60",
    
    "U6_CT413": "UK_GRA_61MBM21CT413_XQ60",
    "U6_CT414": "UK_GRA_61MBM21CT414_XQ60",
    "U6_CT415": "UK_GRA_61MBM21CT415_XQ60",
    "U6_CT416": "UK_GRA_61MBM21CT416_XQ60",
    
    "U6_CT517": "UK_GRA_61MBM21CT517_XQ60",
    "U6_CT518": "UK_GRA_61MBM21CT518_XQ60",
    "U6_CT519": "UK_GRA_61MBM21CT519_XQ60",
    "U6_CT520": "UK_GRA_61MBM21CT520_XQ60",
    
    "U6_CT621": "UK_GRA_61MBM21CT621_XQ60",
    "U6_CT622": "UK_GRA_61MBM21CT622_XQ60",
    "U6_CT623": "UK_GRA_61MBM21CT623_XQ60",
    "U6_CT624": "UK_GRA_61MBM21CT624_XQ60",

    "U8_CT101": "UK_GRA_81MBM21CT101_XQ60",
    "U8_CT102": "UK_GRA_81MBM21CT102_XQ60",
    "U8_CT103": "UK_GRA_81MBM21CT103_XQ60",
    "U8_CT104": "UK_GRA_81MBM21CT104_XQ60",

    "U8_CT205": "UK_GRA_81MBM21CT205_XQ60",
    "U8_CT206": "UK_GRA_81MBM21CT206_XQ60",
    "U8_CT207": "UK_GRA_81MBM21CT207_XQ60",
    "U8_CT208": "UK_GRA_81MBM21CT208_XQ60",

    "U8_CT309": "UK_GRA_81MBM21CT309_XQ60",
    "U8_CT310": "UK_GRA_81MBM21CT310_XQ60",
    "U8_CT311": "UK_GRA_81MBM21CT311_XQ60",
    "U8_CT312": "UK_GRA_81MBM21CT312_XQ60",

    "U8_CT413": "UK_GRA_81MBM21CT413_XQ60",
    "U8_CT414": "UK_GRA_81MBM21CT414_XQ60",
    "U8_CT415": "UK_GRA_81MBM21CT415_XQ60",
    "U8_CT416": "UK_GRA_81MBM21CT416_XQ60",

    "U8_CT517": "UK_GRA_81MBM21CT517_XQ60",
    "U8_CT518": "UK_GRA_81MBM21CT518_XQ60",
    "U8_CT519": "UK_GRA_81MBM21CT519_XQ60",
    "U8_CT520": "UK_GRA_81MBM21CT520_XQ60",

    "U8_CT621": "UK_GRA_81MBM21CT621_XQ60",
    "U8_CT622": "UK_GRA_81MBM21CT622_XQ60",
    "U8_CT623": "UK_GRA_81MBM21CT623_XQ60",
    "U8_CT624": "UK_GRA_81MBM21CT624_XQ60",


    "ENF_CT101": "UK_ENF_11MBM21CT101_XQ01",
    "ENF_CT102": "UK_ENF_11MBM21CT102_XQ01",
    "ENF_CT103": "UK_ENF_11MBM21CT103_XQ01",
    "ENF_CT104": "UK_ENF_11MBM21CT104_XQ01",

    "ENF_CT205": "UK_ENF_11MBM21CT205_XQ01",
    "ENF_CT206": "UK_ENF_11MBM21CT206_XQ01",
    "ENF_CT207": "UK_ENF_11MBM21CT207_XQ01",
    "ENF_CT208": "UK_ENF_11MBM21CT208_XQ01",

    "ENF_CT309": "UK_ENF_11MBM21CT309_XQ01",
    "ENF_CT310": "UK_ENF_11MBM21CT310_XQ01",
    "ENF_CT311": "UK_ENF_11MBM21CT311_XQ01",
    "ENF_CT312": "UK_ENF_11MBM21CT312_XQ01",

    "ENF_CT413": "UK_ENF_11MBM21CT413_XQ01",
    "ENF_CT414": "UK_ENF_11MBM21CT414_XQ01",
    "ENF_CT415": "UK_ENF_11MBM21CT415_XQ01",
    "ENF_CT416": "UK_ENF_11MBM21CT416_XQ01",

    "ENF_CT517": "UK_ENF_11MBM21CT517_XQ01",
    "ENF_CT518": "UK_ENF_11MBM21CT518_XQ01",
    "ENF_CT519": "UK_ENF_11MBM21CT519_XQ01",
    "ENF_CT520": "UK_ENF_11MBM21CT520_XQ01",

    "ENF_CT621": "UK_ENF_11MBM21CT621_XQ01",
    "ENF_CT622": "UK_ENF_11MBM21CT622_XQ01",
    "ENF_CT623": "UK_ENF_11MBM21CT623_XQ01",
    "ENF_CT624": "UK_ENF_11MBM21CT624_XQ01",

    "U6Load": "AGG_GRAI-6 Actual Generation",
    "U7Load": "AGG_GRAI-7 Actual Generation",
    "U8Load": "AGG_GRAI-8 Actual Generation",
    "EnfieldLoad": "AGG_EECL-1 Actual Generation",
}

# Doesnt seem to want to load in 2 yeears of data at one time
START_TIME = datetime(2026,1,1,4,30, tzinfo=timezone.utc)
END_TIME = datetime(2026,1, 1,5,30, tzinfo=timezone.utc)
INTERVAL = "5m"

def iso_z(dt):
    """Convert datetime to UTC string format required by spy.pull"""
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def get_data_from_pi(tags=TAGS, start=START_TIME, end=END_TIME, interval=INTERVAL):
    """Fetch PI tag data and return a DataFrame indexed by UTC timestamp."""
    username = 'p01912@uniper.energy'
    password = '1@zxd45GB1011'
    start = iso_z(start)
    end = iso_z(end)

    if not username or not password:
        raise RuntimeError(
            "Set the PI_USERNAME and PI_PASSWORD environment variables before running."
        )

    session = requests.Session()
    session.auth = HTTPBasicAuth(username, password)
    session.headers.update({"Accept": "application/json"})

    def get_tag_data(column_name, tag_name):
        response = session.get(
            BASE_URL + "points",
            params={"path": rf"\\{PI_SERVER}\{tag_name}"},
            timeout=60,
        )
        response.raise_for_status()

        point = response.json()
        web_id = point.get("WebId")
        if not web_id:
            raise ValueError(f"PI did not return a WebId for tag {tag_name!r}")

        response = session.get(
            BASE_URL + f"streams/{web_id}/interpolated",
            params={
                "startTime": start,
                "endTime": end,
                "interval": interval,
            },
            timeout=180,
        )
        response.raise_for_status()


        rows = []
        for item in response.json()["Items"]:
            value = item["Value"]
            if not item.get("Good", False) or isinstance(value, dict):
                value = None
            rows.append({"Date": item["Timestamp"], column_name: value})

        result = pd.DataFrame(rows, columns=["Date", column_name])
        result["Date"] = pd.to_datetime(result["Date"], utc=True)
        result[column_name] = pd.to_numeric(result[column_name], errors="coerce")
        return result.set_index("Date")

    results = []
    try:
        for column_name, tag_name in tags.items():
            try:
                results.append(get_tag_data(column_name, tag_name))
            except (requests.HTTPError, ValueError) as exc:
                print(
                    f"Skipping tag {tag_name!r} ({column_name}),  {exc}",
                    file=sys.stderr,
                )

        if not results:
            return pd.DataFrame(
                index=pd.DatetimeIndex([], name="Date"),
                columns=list(tags.keys()),
            )

        return pd.concat(results, axis=1).sort_index()
    finally:
        session.close()

def update_data():
    """Append PI values from the end of PIData.csv to the latest 5-minute UTC time."""
    pi_file = APP_DIR / "Data" / "PIData.csv"
    try:
        existing = pd.read_csv(pi_file, index_col="Date", parse_dates=["Date"])
        existing.index = pd.to_datetime(existing.index, utc=True)
    except Exception as e:
        logging.error('No new data found %s', e)
        
    now = datetime.now(timezone.utc)
    end = now.replace(second=0, microsecond=0)
    end -= pd.Timedelta(minutes=end.minute % 5)

    start = existing.index.max()

    logging.info('Start loading new data')
    recent = get_data_from_pi(tags=TAGS, start=start, end=end, interval=INTERVAL)
    logging.info('Retrieved new data')
    if recent.empty:
        logging.info('No new data')
        return existing

    logging.info('concat start)')
    combined = pd.concat([existing, recent])
    combined = combined[~combined.index.duplicated(keep="last")].sort_index()
    combined.index.name = "Date"
    combined.to_csv(pi_file, index_label="Date")
    logging.info('Data Updated to %s', str(end))
    return combined




if __name__ == "__main__":
    df = get_data_from_pi()
    df.fillna(0, inplace = True)
    df.to_csv(APP_DIR / "testdata.csv")
    