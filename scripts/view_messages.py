import json
import sys

separator = "="*40 + "\n"

def print_message(message, message_numbers):
    print("Role:", message["role"])
    print("Timestamp:", message["timestamp"])
    print("Message" + message_numbers + ":\n")
    print(message["content"])
    print(separator)

def main(file_path, show_numbers=False):
    print("File:", file_path)
    print(separator)

    with open(file_path, "r") as messages_file:
        messages = json.load(messages_file)

    total_message_count = 0
    user_message_count = 0
    assistant_message_count = 0

    for message in messages:
        total_message_count += 1
        if message["role"] == "user":
            user_message_count += 1
            print_message(message, f" #{total_message_count} (U#{user_message_count})")
        elif message["role"] == "assistant":
            assistant_message_count += 1
            print_message(message, f" #{total_message_count} (A#{assistant_message_count})")
        else:
            print_message(message, "")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3", sys.argv[0], "</path/to/messages.json>")
        sys.exit(1)

    file_path = sys.argv[1]
    show_numbers = "--show-numbers" in sys.argv
    main(file_path, show_numbers=show_numbers)
