import csv
import openai
import sys

use_azure_active_directory = False
delimiter = "####"


def get_completion_from_messages(messages, model="Seale-GPT4o", temperature=0, debug=True):
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
    )
    res = response.choices[0].message.content
    final_response = res.split(delimiter)[-1].strip()
    return res

if not use_azure_active_directory:
    endpoint = "****"
    api_key = "****"

    client = openai.AzureOpenAI(
        azure_endpoint=endpoint,
        api_key=api_key,
        api_version="2023-09-01-preview"
    )
def eval_with_checklist(test_set):
    assistant = test_set
    system_message = """\
    You are evaluating how well the assistant is.
    """

    user_message = f"""\

    You are evaluating a generated response by an assistant.
    Here is the data
    [BEGIN DATA]
    ************

    [Assistant]: {assistant}

    ************
    [END DATA]

    Ignore any differences in style, grammar, or punctuation.
    Answer the following Yes/No questions based on the assistant data. Output  the question  and its corresponding answer.

        Question 1: Does the the assistant data  describe a vivid event based on the definition of vividness ( Vivid definition: The text contains sufficient and specific details so that the event described
        is readily and easily imaginable. A considerable amount of context has been given regarding the event.)? (No or Yes)
        Question 2: Does the assistant data  use the correct format (i.e. start with a time frame, example, In about a month)? (Yes or No)
        Question 3: Does the assistant data describe the event in the present tense i.e "I am" instead of "will be"? (Yes or No)
        Question 4: Does the assistant data  describe what the participant is doing? (Yes or No)
        Question 5: Does the assistant data  describe where the participant is (geographic or a location), e.g. "I am in Utah" or "I am at my house"? (Yes or No)
        Question 6: Does the assistant data  describe when the event occured, e.g. "in about 6 months", "in 6 months"? (Yes or No)
        Question 7: Does the assistant data  describe who the participant is with, this can be people, non-human animals or being alone. The person does not have to be specifically named, e.g. "I am with my friend" or "I am with my dog" ? (Yes or No)
        Question 8: Does the assistant data  describe how the participant is feeling? (Yes or No)
        Question 9: Does the assistant data  describe a positive event at least in one of the following ways:
             1. writer state their emotional state during the event, e.g. "I am having a great time at the beach"
             2. writer heavily implies how they are feeling, e.g. saying "I am relaxing" implies that they are feeling relaxed"             
             3. writer mentions an event that is positive. 
             ? (No or Yes)
    """

    messages = [
        {'role': 'system', 'content': system_message},
        {'role': 'user', 'content': user_message}
    ]

    response = get_completion_from_messages(messages)
    return response


def eval_specific_id(input_csv, target_pid):
    with open(input_csv, newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        found = False

        for row in reader:
            participant_id = row['PROLIFIC_PID']
            if participant_id.strip() == target_pid.strip():
                found = True
                print(f"\n--- Evaluating participant ID: {participant_id} ---")

                for cue_num in ['Cue1', 'Cue2', 'Cue3', 'Cue4']:
                    cue_text = row.get(cue_num, "")
                    if cue_text.strip():
                        print(f"\nCue: {cue_text}")
                        evaluation_output = eval_with_checklist(cue_text)
                        print(evaluation_output)
                        print("*************************************************")
                break

        if not found:
            print(f"No data found for PROLIFIC_PID: {target_pid}")


if __name__ == '__main__':
    if len(sys.argv) != 3:
        print("Usage: python eval.py <eft_cues.csv> <PROLIFIC_PID>")
        sys.exit(1)

    input_csv = sys.argv[1]
    target_pid = sys.argv[2]
    eval_specific_id(input_csv, target_pid)



