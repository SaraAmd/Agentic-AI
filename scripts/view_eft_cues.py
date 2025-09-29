import json
import sys

separator = "="*40 + "\n"

def print_eft_cue(eft_cue):
    print("Timeframe:", eft_cue["timeframe"])
    print("Extracted cue:\n")
    print(eft_cue["content"])
    print(separator)

def main(file_path):
    print("File:", file_path)
    print(separator)

    with open(file_path, "r") as eft_cues_file:
        eft_cues = json.load(eft_cues_file)

    for eft_cue in eft_cues:
        print_eft_cue(eft_cue)

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3", sys.argv[0], "</path/to/eft_cues.json>")
        sys.exit(1)

    file_path = sys.argv[1]
    main(file_path)
