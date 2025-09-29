
import json
import sys
import openai
import csv

use_azure_active_directory = False
delimiter = "####"
def get_completion_from_messages(messages, model="Seale-GPT4o", temperature=0,  debug=True):

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
    )

    res =response.choices[0].message.content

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


def eval_with_checklist(test_set, inputid):

    assistant = test_set
    # completion = assistant_answer

    system_message = """\
     You are evaluating how well the assistant is.
    
    """

    user_message = f"""\
    You are evaluating a generated response by an assistant.\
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

def eval(input_file, input_id):
# Load the JSON data from a file
    with open(input_file, 'r') as json_file:
        data = json.load(json_file)

# Example inputid
    inputid = input_id

# # Prepare the CSV file with inputid in the name
#     csv_filename = f'Eval_{inputid}.csv'
#     with open(csv_filename, 'w', newline='') as csv_file:
#         writer = csv.writer(csv_file)

    # Write the header based on the questions
    #     writer.writerow([
    #     'EFT_Cue',
    #     'Timeframe',
    #     'Question 1: Does the assistant data describe a vivid event? (Yes or No)',
    #     'Question 2: Does the assistant data  use the correct format (i.e. start with a time frame, example, In about a month)? (Yes or No)',
    #     'Question 3: Does the assistant data describe the event in the present tense i.e instead of "going to" or "will be", it is "am" or "at"? (Yes or No)',
    #     'Question 4: Does the assistant data  describe what the participant is doing? (Yes or No)',
    #     'Question 5: Does the assistant data  where the participant is (geographic or specific location), e.g. "I am in Utah" or "I am at my house"? (Yes or No)',
    #     'Question 6: Does the assistant data  describe when the event occured, e.g. "in about 6 months"? (Yes or No)',
    #     'Question 7: Does the assistant data  describe who the participant is with, this can be people, non-human animals or being alone. The person does not have to be specifically named, e.g. "I am with my friend" or "I am with my dog" ? (Yes or No)',
    #     'Question 8: Does the assistant data  describe how the participant is feeling? (Yes or No)',
    #     'Question 9: Does the assistant data  describe a positive event at least in one of the following ways:'
    #          '1. writer state their emotional state during the event, e.g. "I am having a great time at the beach"'
    #          '2. writer heavily implies how they are feeling, e.g. saying "I am relaxing" implies that they are feeling relaxed"'
    #          '3. writer mentions an event that is positive. '
    #          '? (Yes or No)',
    #     ])

    # Process each item in the JSON data
    for item in data:
        content = item['content']
            #print(content)
        timeframe = item['timeframe']
            #print(timeframe)

        # Get the evaluation result
        evaluation_output = eval_with_checklist(content, inputid)
        print(f"cue: {content}")
        print(f"Timeframe: {timeframe}")
        print(evaluation_output)
        print("*************************************************")

        # Extract the responses from the evaluation output
            #responses = [line.split('- ')[1] for line in evaluation_output.split('\n') if line.startswith('-')]
            #print(responses)
        # Print the output before saving
        #     print(f"Timeframe: {timeframe}")
        #     for i, response in enumerate(responses):
        #         print(f"Question {i + 1}: {response}")
        #     print("-" * 50)

        # Write the row with the timeframe and responses
            #writer.writerow([content]+[timeframe] + responses)

    #print(f"Data has been successfully written to {csv_filename}")


#run the script with the correct arguments: the JSON file containing the eft cues and use id.
if __name__ == '__main__':
    if len(sys.argv) != 3:
        print("Usage: python eval.py <eft_cues.json>")
        sys.exit(1)

    input_file = sys.argv[1]
    input_id = sys.argv[2]
    eval(input_file, input_id)
