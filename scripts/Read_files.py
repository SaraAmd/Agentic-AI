

import os
import json
import csv

def extract_cues_to_csv(start_code, end_code, base_path='.'):
    # Extract numeric range
    start_num = int(start_code.replace("Seale", ""))
    end_num = int(end_code.replace("Seale", ""))

    data_rows = []

    for num in range(start_num, end_num + 1):
        folder_name = f"Seale{num:03d}"
        json_path = os.path.join(base_path, folder_name, "eft_cues.json")

        if not os.path.exists(json_path):
            continue

        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

                # Skip if not a list or not exactly 8 items
                if not isinstance(data, list) or len(data) != 7:
                    continue

                for item in data:
                    cue = item.get("content", "").strip()
                    if cue:
                        data_rows.append({"Id": folder_name, "Cue": cue})

        except (json.JSONDecodeError, IOError):
            continue  # Skip malformed or unreadable JSON files

    # Write to CSV
    output_file = f"cues_{start_code}_to_{end_code}.csv"
    with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=["Id", "Cue"])
        writer.writeheader()
        writer.writerows(data_rows)

    print(f"CSV created: {output_file} with {len(data_rows)} rows.")

# Example call
extract_cues_to_csv("USER_ID", "USER_ID", base_path="PATH")
