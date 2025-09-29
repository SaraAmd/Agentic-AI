import json
import sys
from datetime import datetime

import matplotlib.pyplot as plt
import numpy as np


def read_events_json(input_file):
    with open(input_file, 'r') as f:
        return json.load(f)

# Helper function to calculate time difference in seconds
def calculate_delay(start, end):
    return (end - start).total_seconds()

def process_timestamps(events):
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
            duration_difference = duration_to_last_token - duration_to_first_token
            durations.append([duration_to_first_token, duration_to_last_token, duration_difference])

            # Reset timestamps for the next message
            send_message_time = None
            first_token_time = None
            last_token_time = None

    return durations

# https://matplotlib.org/stable/gallery/lines_bars_and_markers/barchart.html#grouped-bar-chart-with-labels
def plot_durations(durations_rows, image_filename=None):
    durations_dict = {
        'First Token': [],
        'Last Token': [],
        'Response Generation': [],
    }

    # Restructure data as dicts instead of rows
    for row in durations_rows:
        durations_dict['First Token'].append(row[0])
        durations_dict['Last Token'].append(row[1])
        durations_dict['Response Generation'].append(row[2])

    labels = [str(n) for n in range(len(durations_rows))]

    x = np.arange(len(labels))  # the label locations
    width = 0.25  # the width of the bars
    multiplier = 0

    fig, ax = plt.subplots(layout='constrained')

    for attribute, measurement in durations_dict.items():
        offset = width * multiplier
        rects = ax.bar(x + offset, measurement, width, label=attribute)
        # ax.bar_label(rects, padding=3)
        multiplier += 1

    # Add some text for labels, title and custom x-axis tick labels, etc.
    ax.set_ylabel('Time (seconds)')
    ax.set_title('LLM response times')
    # ax.set_xticks(x + width, labels)
    ax.legend(loc='upper left', ncols=3)

    plt.grid(axis='y')

    if image_filename:
        fig.savefig(image_filename)
        plt.close(fig)
    else:
        plt.show()


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python plot_message_events.py <events.json>")
        sys.exit(1)

    input_file = sys.argv[1]
    events = read_events_json(input_file)
    durations = process_timestamps(events)

    # show plot
    image_filename = f'{input_file}.png' if '--interactive' not in sys.argv else ''
    plot_durations(durations, image_filename)
