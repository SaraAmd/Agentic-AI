import pandas as pd
import openai
import csv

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
    return final_response

if not use_azure_active_directory:
    endpoint = "https://seale-openai.openai.azure.com/"
    api_key = "dc65cfc3897a4ddf933b3b060eae7573"

    client = openai.AzureOpenAI(
        azure_endpoint=endpoint,
        api_key=api_key,
        api_version="2023-09-01-preview"
    )

def eval_with_checklist(cue):
    system_message = """\
    You are evaluating how well the assistant is.
    """

    user_message = f"""\ 
    You are evaluating a generated response by an assistant.
    Here is the data
    [BEGIN DATA]
    ************
    [Assistant]: {cue}
    ************
    [END DATA]
    Ignore any differences in style, grammar, or punctuation.
    Answer the following Yes/No questions based on the assistant data. Output the question and its corresponding answer.
    Question 1: Does the assistant data describe a vivid event? (Yes or No)
    Question 2: Does the assistant data use the correct format? (Yes or No)
    Question 3: Does the assistant data describe the event in the present tense i.e "I am" instead of "will be"? (Yes or No)
    Question 4: Does the assistant data describe what the participant is doing? (Yes or No)
    Question 5: Does the assistant data describe where the participant is? (Yes or No)
    Question 6: Does the assistant data describe when the event occurred? (Yes or No)
    Question 7: Does the assistant data describe who the participant is with? (Yes or No)
    Question 8: Does the assistant data describe how the participant is feeling? (Yes or No)
    Question 9: Does the assistant data describe a positive event? (Yes or No)
    """

    messages = [
        {'role': 'system', 'content': system_message},
        {'role': 'user', 'content': user_message}
    ]

    response = get_completion_from_messages(messages)
    return response

def process_data(input_file, output_file):
    # Load the CSV data
    data = pd.read_csv(input_file)

    # Filter rows with "chatbot" in the "source" column
    filtered_data = data[data["source"] == "chatbot"]

    # Prepare output DataFrame
    output_data = filtered_data[["cue"]].copy()

    # Process each text and evaluate
    questions = [
        "Question 1", "Question 2", "Question 3", "Question 4",
        "Question 5", "Question 6", "Question 7", "Question 8", "Question 9"
    ]
    for question in questions:
        output_data[question] = ""

    for index, row in filtered_data.iterrows():
        cue = row["cue"]
        evaluation_output = eval_with_checklist(cue)

        # Extract answers from the model's output
        answers = {q: "No" for q in questions}  # Default all answers to "No"
        for line in evaluation_output.split("\n"):
            if line.startswith("Question"):
                question_number, answer = line.split(": ")
                answers[question_number.strip()] = answer.strip()

        # Update output DataFrame
        for question in questions:
            output_data.at[index, question] = answers.get(question, "No")

    # Save the results to a new CSV file
    output_data.to_csv(output_file, index=False)

    # Report results
    report_results(output_data, questions)

def report_results(output_data, questions):
    # Calculate "Yes" ratios for each question
    results = {}
    for question in questions:
        yes_count = (output_data[question] == "Yes").sum()
        total_count = len(output_data)
        yes_ratio = yes_count / total_count * 100
        results[question] = yes_ratio

    # Print the report
    print("Evaluation Results:")
    for question, ratio in results.items():
        print(f"{question}: {ratio:.2f}% 'Yes'")

if __name__ == "__main__":
    input_file = "study2Data.csv"
    output_file = "EvaluationResults.csv"
    process_data(input_file, output_file)
