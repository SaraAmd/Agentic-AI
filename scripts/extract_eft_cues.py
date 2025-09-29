import json
import re
import sys

eft_cue_pattern = re.compile(r"^\"?In about(.+?)(?=\n|$)", flags=re.IGNORECASE | re.MULTILINE)
eft_timeframe_pattern = re.compile(r"(?<=In about ).+?(?=,)", flags=re.IGNORECASE)

def extract_eft_cue(message):
    # Return nothing if no EFT cue is found
    eft_cue_match = eft_cue_pattern.search(message["content"].strip())
    if eft_cue_match is None:
        return

    # EFT cue content from regex match object
    eft_cue_content = eft_cue_match.group(0).strip('"')

    # Extract timeframe from cue
    eft_timeframe_match = eft_timeframe_pattern.search(eft_cue_content)
    eft_timeframe = eft_timeframe_match.group(0) if eft_timeframe_match is not None else "?"

    return eft_cue_content, eft_timeframe

def main(messages_file_path, eft_cues_file_path):
    # Read messages from JSON file
    with open(messages_file_path, "r") as messages_file:
        messages = json.load(messages_file)

    # Extract cues from messages
    eft_cues = []
    for message in messages:
        eft_cue = extract_eft_cue(message)
        if eft_cue is not None:
            eft_cues.append(eft_cue)

    # Write extracted EFT cues to new JSON file
    with open(eft_cues_file_path, "w") as eft_cues_file:
        eft_cues_file.write(json.dumps([
            {
                "content": eft_cue[0],
                "timeframe": eft_cue[1],
            } for eft_cue in eft_cues
        ]))

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3", sys.argv[0], "</path/to/messages.json> </path/to/eft_cues.json>")
        sys.exit(1)

    messages_file_path = sys.argv[1]
    eft_cues_file_path = sys.argv[2]
    main(messages_file_path, eft_cues_file_path)
