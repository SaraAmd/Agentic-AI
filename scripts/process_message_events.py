import json
import csv
import sys
from datetime import datetime


# Helper function to calculate time difference in seconds
def calculate_delay(start, end):
    return (end - start).total_seconds()

def process_timestamps(input_file):
    with open(input_file, 'r') as f:
        events = json.load(f)

    # Variables store the relevant timestamps
    send_message_time = None
    first_token_time = None
    last_token_time = None

    durations = []

    for event in events:
        if event['action'] == 'send_message':
            send_message_time = datetime.fromisoformat(event['timestamp'])
        elif event['action'] == 'first_token':
            first_token_time = datetime.fromisoformat(event['timestamp'])
        elif event['action'] == 'last_token':
            last_token_time = datetime.fromisoformat(event['timestamp'])

        # If we have all three timestamps, calculate the durations
        if send_message_time and first_token_time and last_token_time:
            duration_to_first_token = calculate_delay(send_message_time, first_token_time)
            duration_to_last_token = calculate_delay(send_message_time, last_token_time)
            durations.append([duration_to_first_token, duration_to_last_token])

            # Reset timestamps for the next message
            send_message_time = None
            first_token_time = None
            last_token_time = None

    # Write the durations to a CSV file
    output_file = input_file.replace('.json', '_durations.csv')
    with open(output_file, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['first_token_delay', 'last_token_delay'])
        writer.writerows(durations)

    print(f'Delays written to {output_file}')

if __name__ == '__main__':
    if len(sys.argv) != 2:
        print("Usage: python process_message_events.py <events.json>")
        sys.exit(1)

    input_file = sys.argv[1]
    process_timestamps(input_file)
