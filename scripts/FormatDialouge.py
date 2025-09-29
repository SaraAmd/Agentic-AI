import json
import re
import sys


def formatDialpig(json_file_path, txt_file_path, greeting_file_path):
    # Read the greeting from the greeting file
    with open(greeting_file_path, 'r') as greeting_file:
        greeting_content = greeting_file.read().strip()  # Strip any leading/trailing whitespace

    # Remove <strong> and </strong> tags using regular expression from the greeting content
    greeting_content = re.sub(r'</?strong>', '', greeting_content)

    # Path to the JSON file
    json_file_path = json_file_path

    # Path to save the TXT file
    txt_file_path = txt_file_path

    # Read JSON file
    with open(json_file_path, 'r') as json_file:
        data = json.load(json_file)

    # Remove the "timestamp" key and its value
    for item in data:
        if 'timestamp' in item:
            del item['timestamp']

    # Prepare text data to write to file
    output_lines = []

    # Add the greeting with the role EFTeacher at the beginning
    output_lines.append(f"EFTeacher: {greeting_content}\n\n")

    # Process each item and replace "content" field
    for item in data:
        if 'role' in item:
            # Replace "\n\n" with actual new lines in the content
            content = item['content'].replace("\\n\\n", "\n\n")
            # Remove <strong> and </strong> tags using regular expression
            content = re.sub(r'</?strong>', '', content)
            if item['role'] == 'assistant':
                output_lines.append(f"EFTeacher: {content}\n")
            else:
                output_lines.append(f"{item['role']}: {content}\n")

    # Write the output lines to a TXT file
    with open(txt_file_path, 'w') as txt_file:
        txt_file.writelines(output_lines)

    print("Conversion successful. TXT file saved at:", txt_file_path)


if __name__ == '__main__':
    if len(sys.argv) != 4:
        print("Usage: python FormatDialouge.py <messages.json> <outputfile.txt> <assistant_greeting.txt>")
        sys.exit(1)

    input_file = sys.argv[1]
    txt_file_path = sys.argv[2]
    greeting_file_path = sys.argv[3]

    formatDialpig(input_file, txt_file_path, greeting_file_path)
