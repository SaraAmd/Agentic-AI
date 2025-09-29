import tiktoken
import json
import sys

def read_text_file(file_path):
    with open(file_path, 'r') as file:
        content = file.read().strip()
    return content

def remove_timestamps_from_json(file_path):
    # Read the JSON file
    with open(file_path, 'r') as file:
        data = json.load(file)

    # Function to remove timestamp keys
    def remove_timestamps(obj):
        if isinstance(obj, dict):
            # Create a new dictionary without the "timestamp" key
            return {k: remove_timestamps(v) for k, v in obj.items() if k != 'timestamp'}
        elif isinstance(obj, list):
            # Apply the function to each item in the list
            return [remove_timestamps(item) for item in obj]
        else:
            return obj

    # Remove timestamps from the data
    modified_data = remove_timestamps(data)

    # Write the modified JSON data back to the file
    with open(file_path, 'w') as file:
        json.dump(modified_data, file, indent=4)

    # Return the modified data
    return modified_data

# https://github.com/openai/openai-cookbook/blob/main/examples/How_to_count_tokens_with_tiktoken.ipynb
# https://azure.microsoft.com/en-us/pricing/details/cognitive-services/openai-service/
def num_tokens_from_messages_edit(messages, system_message, first_assistant_message, model="gpt-4-0613"):
    """Return the number of tokens used by a list of messages, counted separately for 'user' and 'assistant' roles."""
    try:
        encoding = tiktoken.encoding_for_model(model)
    except KeyError:
        print("Warning: model not found. Using cl100k_base encoding.")
        encoding = tiktoken.get_encoding("cl100k_base")

    if model in {
        "gpt-3.5-turbo-0613",
        "gpt-3.5-turbo-16k-0613",
        "gpt-4-0314",
        "gpt-4-32k-0314",
        "gpt-4-0613",
        "gpt-4-32k-0613",
    }:
        tokens_per_message = 3
        tokens_per_name = 1
    elif model == "gpt-3.5-turbo-0301":
        tokens_per_message = 4  # every message follows {role/name}\n{content}\n
        tokens_per_name = -1  # if there's a name, the role is omitted
    elif "gpt-3.5-turbo" in model:
        return num_tokens_from_messages_edit(messages, model="gpt-3.5-turbo-0613")
    elif "gpt-4" in model:
        return num_tokens_from_messages_edit(messages, model="gpt-4-0613")
    else:
        raise NotImplementedError(
            f"""num_tokens_from_messages() is not implemented for model {model}. See https://github.com/openai/openai-python/blob/main/chatml.md for information on how messages are converted to tokens."""
        )

    user_tokens = 0
    assistant_tokens = 0

    # Include system message tokens
    num_tokens = tokens_per_message + len(encoding.encode(system_message))
    user_tokens += num_tokens

    # Include the first assistant message tokens
    num_tokens = tokens_per_message + len(encoding.encode(first_assistant_message))
    assistant_tokens += num_tokens

    for i, message in enumerate(messages):
        role = message.get("role")
        num_tokens = tokens_per_message

        for key, value in message.items():
            num_tokens += len(encoding.encode(value))
            if key == "name":
                num_tokens += tokens_per_name

        if role == "user":
            # Include all previous messages plus system message and first assistant message
            context_messages = messages[:i] + [{"role": "system", "content": system_message}, {"role": "assistant", "content": first_assistant_message}]
            num_tokens += sum([tokens_per_message + len(encoding.encode(m["content"])) for m in context_messages])

            user_tokens += num_tokens
        elif role == "assistant":
            assistant_tokens += num_tokens

    # Every reply is primed with assistant, adding these tokens to the assistant count
    assistant_tokens += 3

    print(f"user: {user_tokens} tokens, assistant_tokens: {assistant_tokens} tokens, Total_Token: {user_tokens + assistant_tokens} tokens")

    return {"user": user_tokens, "assistant": assistant_tokens, "Total_Token": user_tokens + assistant_tokens}

def price(input_file, system_message_file, first_assistant_message_file):
    input_pricing = 0.0104
    output_pricing = 0.0312
    messages = remove_timestamps_from_json(input_file)
    system_message = read_text_file(system_message_file)
    first_assistant_message = read_text_file(first_assistant_message_file)
    num_token = num_tokens_from_messages_edit(messages, system_message, first_assistant_message, "gpt-4-0613")
    input_price = (num_token['user'] / 1000) * input_pricing
    output_price = (num_token['assistant'] / 1000) * output_pricing
    total_price = input_price + output_price
    print("total price is: ", total_price)

# correct arguments: the JSON file containing the conversation, the text file containing the system message, and the text file containing the first assistant message.
if __name__ == '__main__':
    if len(sys.argv) != 4:
        print("Usage: python pricing.py <messages.json> <system_message.txt> <first_assistant_message.txt>")
        sys.exit(1)

    input_file = sys.argv[1]
    system_message_file = sys.argv[2]
    first_assistant_message_file = sys.argv[3]
    price(input_file, system_message_file, first_assistant_message_file)
