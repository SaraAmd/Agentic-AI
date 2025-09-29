import sys
import json
from datetime import datetime


#   function to read the JSON file and extract timestamps
def read_timestamps_from_json(file_path):
    with open(file_path, 'r') as file:
        data = json.load(file)

    # Extract the first "login" and the last "last_token" timestamps
    first_timestamp = None
    last_timestamp = None

    for item in data:
        if item.get("action") == "login" and not first_timestamp:
            first_timestamp = item.get("timestamp")
        elif item.get("action") == "last_token":
            last_timestamp = item.get("timestamp")

    return first_timestamp, last_timestamp


# function to calculate the duration between two timestamps
def calculate_duration(first_timestamp, last_timestamp):
    first_time = datetime.fromisoformat(first_timestamp)
    last_time = datetime.fromisoformat(last_timestamp)

    duration = last_time - first_time

    total_seconds = int(duration.total_seconds())
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    microseconds = duration.microseconds

    return hours, minutes, seconds, microseconds

if __name__ == '__main__':
    if len(sys.argv) != 2:
        print("Usage: python pricing.py <events.json>")
        sys.exit(1)

    file_path = sys.argv[1]
    # Read timestamps from the JSON file
    first_timestamp, last_timestamp = read_timestamps_from_json(file_path)

    # Check if both timestamps were found
    if first_timestamp and last_timestamp:
        # Calculate the duration between the timestamps
        hours, minutes, seconds, microseconds = calculate_duration(first_timestamp, last_timestamp)

        # Print the duration
        print(f"Duration: {hours} hours, {minutes} minutes, {seconds} seconds, {microseconds} microseconds")
    else:
        print("Required timestamps not found in the JSON file.")
