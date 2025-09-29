import csv
import json
import os
import re
import secrets
import sys
from datetime import datetime
from datetime import timezone
from functools import wraps
from pathlib import Path
from traceback import format_exception
from typing import List

# Quart
from quart import Quart
from quart import redirect
from quart import request
from quart import send_from_directory
# Quart-Auth
from quart_auth import QuartAuth
from quart_auth import AuthUser as QuartAuthUser
from quart_auth import current_user
from quart_auth import login_user
from quart_auth import login_required
from quart_auth import logout_user
# Werkzeug library
from werkzeug.exceptions import HTTPException
# .env file loader
from dotenv import load_dotenv
# Requests HTTP library
import requests

# Custom authenticator
from backend.authenticator import Authenticator
from backend.authenticator import AuthError
from backend.authenticator import DuplicateUserError
# Custom database and types
from backend.database import Database
from backend.database import User
# Custom LLM clients
from backend.llm_clients import OllamaClient
from backend.llm_clients import AzureOpenAIClient


# Global Quart app object
app = Quart(__name__)

# Regex pattern for identifying/extracting EFT cues and their timeframes
eft_cue_pattern = re.compile(r"^\"?(In )?(\w+ )?(\w+ )((?:month|year)s?).+$", flags=re.IGNORECASE | re.MULTILINE)

# Conversion table for standardizing timeframe strings
written_to_numeric = {
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "six": "6",
    "seven": "7",
    "eight": "8",
    "nine": "9",
    "ten": "10",
    "eleven": "11",
    "twelve": "12",
    "a": "1",
}


# ********** Helper Functions **********

def requires_json_parameters(parameters: List[str]):
    """
    Decorator indicating and enforcing required JSON parameters in a POST request.

    This decorator checks if the specified JSON parameters are present in a POST
    request's JSON data. If any of the parameters are missing, it returns an API error
    indicating the missing parameters.

    Parameters:
    - parameters (List[str]): A list of the route's required JSON parameter keys

    See Also:
    - https://docs.python.org/3/library/functools.html
    - https://stackoverflow.com/a/42769789
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            request_data = await request.get_json()
            missing_parameters = [p for p in parameters if p not in request_data]
            if missing_parameters:
                return api_error_missing_parameters(missing_parameters)
            return await func(*args, **kwargs)
        return wrapper
    return decorator

def get_storage_path(path: str=""):
    """
    TODO
    """
    return Path(os.getenv("STORAGE_ROOT", "storage"), path)

def get_prompt(name: str, **placeholders):
    """
    TODO
    """
    prompt_content = app.prompts.get(name)

    # Return warning message if prompt is not found
    if prompt_content is None:
        return f"No prompt was loaded for '{name}'. The file `prompts/{name}.txt` in the app's storage directory either does not exist or could not be loaded. Please contact an administrator for assistance."

    # Apply placeholder substitutions
    for key, value in placeholders.items():
        to_replace = "{" + key + "}"
        prompt_content = prompt_content.replace(to_replace, str(value))

    return prompt_content


# ********** Signup Authentication **********

class AuthUser(QuartAuthUser):
    """
    Wrapper class for Quart-Auth representing a user in the database.

    This class extends Quart-Auth's AuthUser class to provide additional functionality
    for resolving a Quart-Auth user's corresponding database User object.

    Attributes:
    - _resolved (bool): Internal flag indicating whether user data is resolved or not.
    - _db_user (User or None): The retrieved User object (if any)

    Methods:
    - _resolve: Internal method to resolve the database User object.
    - db_user: Property method to retrieve the appropriate User object from the database.

    Example:

        ```
        user = AuthUser("user_id")
        user_from_db = await user.db_user
        ```

    See Also:
    - https://pgjones.gitlab.io/quart-auth/how_to_guides/extending.html
    """

    def __init__(self, auth_id):
        """
        Initializes an AuthUser object.

        Parameters:
        - auth_id: The user's unique ID in the database
        """
        super().__init__(auth_id)
        self._resolved = False
        self._db_user = None

    async def _resolve(self):
        """
        Helper method to resolve user data from the database if not already resolved.
        """
        if not self._resolved:
            async with app.db.async_session() as session:
                self._db_user = await app.db.get_user(session, self.auth_id)

    @property
    async def db_user(self) -> User:
        """
        Retrieves the appropriate User object from the database.

        Returns:
        - User: The retrieved User object
        """
        await self._resolve()
        return self._db_user


async def submit_extracted_cues(user: User, eft_cues: List[str]):
    """
    Submits extracted EFT cues to Qualtrics by creating a mailing list contact.

    Parameters:
    - user (User): The database User object to submit cues for
    - eft_cues (List[str]): The extracted EFT cues' contents
    """
    # Variables
    endpoint = os.getenv("QUALTRICS_ENDPOINT")
    pool_id = os.getenv("QUALTRICS_DIRECTORY_ID")
    list_id = os.getenv("QUALTRICS_MAILING_LIST_ID")
    api_key = os.getenv("QUALTRICS_API_KEY")

    # Put EFT cues into dictionary for API request payload
    cues_dict = {}
    for i in range(min(len(eft_cues), app.eft_cue_target)):
        key = f"Cue{i+1}"
        cues_dict[key] = eft_cues[i]

    # Request parameters
    url = f"{endpoint}/directories/{pool_id}/mailinglists/{list_id}/contacts"
    payload = {
        "firstName": "N/A",
        "lastName": "N/A",
        "email": "not.provided@email.com",
        # "phone": phone,
        "extRef": user.id,  # Unique identifier, example: EFT12
        "language": "string",
        "unsubscribed": False,
        "embeddedData": cues_dict,
    }
    headers = {
        "X-API-TOKEN": api_key,
    }

    # Make Qualtrics API call
    response = requests.post(url, json=payload, headers=headers)

@app.route("/auth/signup", methods=["POST"])
@requires_json_parameters(["username", "password"])
async def auth_signup():
    """
    Registers a user in the local database and the configured Qualtrics mailing list.

    Parameters:
    - username (str): The ID to use for future authentication
    - password (str): The password to use for future authentication

    Example:

        ```
        POST /auth/signup
        Content-Type: application/json

        {
            "username": "new_user",
            "password": "ex@mp1e_P@SSw0rd"
        }
        ```

    Returns:
    - 200 OK: Signup was successful
    - 400 Bad Request: Missing required request parameters
    - 409 Conflict: Attempted to register duplicate user
    - 500 Internal Server Error: Failed to register on Qualtrics
    """
    # Create user account in local database
    try:
        request_data = await request.get_json()
        user = await app.auth.register(
            request_data["username"],
            request_data["password"],
        )
    except KeyError as e:
        # Missing required parameter
        return api_error_exception(e, code=400)
    except DuplicateUserError as e:
        return api_error_exception(e, code=409)

    # TODO register user on Qualtrics
    # create_qualtrics_contact

    # Successful signup
    login_user(AuthUser(user.id))
    return {"username": user.id}

@app.route("/auth/login", methods=["POST"])
@requires_json_parameters(["username", "password"])
async def auth_login():
    """
    Authenticates a user with their ID and password.

    If successful, a session authorization cookie will be set in the response. Also
    records a "login" event.

    Parameters:
    - username (str): The ID of the user to authenticate as
    - password (str): The password to authenticate with

    Example:

        ```
        POST /auth/login
        Content-Type: application/json

        {
            "username": "example_user",
            "password": "ex@mp1e_P@SSw0rd"
        }
        ```

    Returns:
    - 200 OK: Authentication was successful
    - 400 Bad Request: Missing required request parameters
    - 401 Unauthorized: Invalid credentials were provided
    - 403 Forbidden: Interaction already completed
    """
    # Authenticate against local database
    try:
        request_data = await request.get_json()
        user = await app.auth.authenticate(
            request_data["username"],
            request_data["password"],
        )
    except KeyError as e:
        # Missing required parameter
        return api_error_exception(e, code=400)
    except AuthError as e:
        # Invalid credentials
        return api_error_exception(e, code=401)

    # Prevent login if interaction was completed
    async with app.db.async_session() as session:
        db_user = await app.db.get_user(session, user.id)
        # Assume interaction is complete if usability assessment has responses
        eft_cue_count = len((await app.db.get_eft_cues(session, db_user.id)).all())
        if eft_cue_count >= app.eft_cue_target:
            return api_error_generic("Forbidden", "This user has already completed their website interaction.", code=403)

    # Successful login
    login_user(AuthUser(user.id))
    await app.db.record_user_event(user.id, "login", datetime.now(timezone.utc))
    return {"username": user.id}

@app.route("/auth/login_redirect")
async def auth_login_redirect():
    """
    Authenticates a user with their ID and password.

    Unlike with auth_login, credentials are set in the URL's query parameters. This is
    less secure, but necessary if automatic login is desired and the source application
    cannot perform POST requests (as with a Qualtrics redirect). If successful, a
    session authorization cookie will be set in the response, and the user will be
    redirected to the website's homepage. Also records a "login" event.

    Parameters:
    - username (str): The ID of the user to authenticate as
    - password (str): The password to authenticate with

    Returns:
    - 302 Found: Authentication was successful, redirect to homepage
    - 400 Bad Request: Missing required request parameters
    - 401 Unauthorized: Invalid credentials were provided
    """
    # Authenticate against local database
    try:
        request_data = request.args
        user = await app.auth.authenticate(
            request_data["username"],
            request_data["password"],
        )
    except KeyError as e:
        # Missing required parameter
        return api_error_exception(e, code=400)
    except AuthError as e:
        # Invalid credentials
        return api_error_exception(e, code=401)

    # Successful login
    login_user(AuthUser(user.id))
    await app.db.record_user_event(user.id, "login", datetime.now(timezone.utc))

    # Redirect
    return redirect("/home")

@app.route("/auth/logout")
async def auth_logout():
    """
    Logs out the currently authenticated user, if any.

    The response will signal the user's browser to blank/unset the session authorization
    cookie. This also records a "logout" event if the user was previously logged in.
    """
    user_id = current_user.auth_id
    if user_id is not None:
        await app.db.record_user_event(user_id, "logout", datetime.now(timezone.utc))
    logout_user()
    return {}


# ********** Interaction Checkpoints **********

@app.route("/api/user_checkpoints")
@login_required
async def api_user_checkpoints():
    """
    Returns checkpoint progress information for the currently authenticated user.

    The returned information indicates which steps the user needs to complete for their
    interaction with the website. Specifically, these are the the demographics survey, a
    conversation with the chatbot to generate EFT cues, and the usability assessment.

    Extra information is also provided to allow more detailed progress indication on a
    user interface. This includes the user's unique Qualtrics demographics survey
    response ID, the current number of generated EFT cues, and the target number of cues
    to generate.

    Example:

        ```
        GET /api/user_checkpoints

        Response:
        {
            "user_id": "SOME_LOGIN_ID",
            "values": {
                "survey_id": "SOME_UNIQUE_RESPONSE_ID",
                "eft_cue_count": 3,
                "eft_cue_target": 7
            },
            "checkpoints": {
                "needs_demographics_survey": false,
                "needs_generated_eft_cues": true,
                "needs_usability_assessment": true
            }
        }
        ```
    """
    current_db_user = await current_user.db_user
    async with app.db.async_session() as session:
        # Count EFT cues stored in database for user
        eft_cue_count = len((await app.db.get_eft_cues(session, current_db_user.id)).all())

        # Determine checkpoint progress
        needs_demographics_survey = current_db_user.survey_id is None
        needs_generated_eft_cues = eft_cue_count < app.eft_cue_target
        needs_usability_assessment = current_db_user.usability_assessment is None

        return {
            "user_id": current_db_user.id,
            "values": {
                "survey_id": current_db_user.survey_id,
                "eft_cue_count": eft_cue_count,
                "eft_cue_target": app.eft_cue_target,
            },
            "checkpoints": {
                "needs_demographics_survey": needs_demographics_survey,
                "needs_generated_eft_cues": needs_generated_eft_cues,
                "needs_usability_assessment": needs_usability_assessment,
            }
        }

@app.route("/api/submit_survey/<survey_id>")
@login_required
async def api_submit_survey(survey_id):
    current_db_user = await current_user.db_user
    async with app.db.async_session() as session, session.begin():
        await app.db.update_user(session, current_db_user.id, survey_id=survey_id)
        return redirect("/home")

@app.route("/api/get_messages")
@login_required
async def api_get_messages():
    """
    Gets all messages stored in the database for the currently authenticated user.

    Returned messages are pre-sorted in ascending chronological order (oldest-first).
    Timestamps are stored in UTC and returned as strings in ISO 8601 format, matching the
    pattern "YYYY-MM-DDTHH:MM:SS[.ffffff]". Role will be one of "user" or "assistant",
    depending on if the associated message was from the user or langage model.

    Example:

        ```
        GET /api/get_messages

        Response:
        {
            "messages": [
                {
                    "content": "Hello!",
                    "role": "user",
                    "timestamp": "2000-01-31T10:05:00.123456"
                },
                {
                    "content": "Hello, user! What can I help you with?",
                    "role": "assistant",
                    "timestamp": "2000-01-31T10:05:01.789123"
                }
            ]
        }
        ```
    """
    current_db_user = await current_user.db_user
    async with app.db.async_session() as session:
        # Get messages and extracted EFT cues from database
        messages = await app.db.get_messages(session, current_db_user.id)
        eft_cues = await app.db.get_eft_cues(session, current_db_user.id)

        # Inject chatbot greeting into conversation
        greeting_message = {
            "content": get_prompt("assistant_greeting", eft_cue_target=app.eft_cue_target),
            "role": "assistant",
        }

        return {
            "messages": [greeting_message] + [m.to_dict() for m in messages],
            "eft_cues": [c.content for c in eft_cues],
        }

@app.route("/api/send_message", methods=["POST"])
@login_required
@requires_json_parameters(["content"])
async def api_send_message():
    """
    Sends a chat message to the configured language model and streams back the response
    token-by-token.

    Both the sent chat message and response are saved in the database for the currently
    authenticated user. If the response message contains an EFT cue, it will also be
    extracted and stored. The language model to use is configured at startup. Response
    tokens are streamed back to the user as newline-delimited JSON objects (Content-Type:
    application/x-ndjson). Also records a "send_message" event.

    Parameters:
    - content (str): The message to send to the language model

    Example:

        ```
        POST /api/send_message
        Content-Type: application/json

        {
            "content": "Hello, chatbot!"
        }

        Response:
        {"content": "Hi"}
        {"content": " there"}
        {"content": "!"}
        ...
        ```
    """
    current_db_user = await current_user.db_user
    async with app.db.async_session() as session, session.begin():
        # Get user message content
        try:
            request_data = await request.get_json()
            user_message = request_data["content"]
        except KeyError:
            return api_error("Missing message content", code=400)

        # Add user message to database
        timestamp = datetime.now(timezone.utc)
        await app.db.add_message(session, current_db_user.id, user_message, "user", timestamp)

        # Get previous conversation messages from database
        db_messages = await app.db.get_messages(session, current_db_user.id)
        db_messages = [m.to_dict() for m in db_messages]

        # Count EFT cues in database
        async with app.db.async_session() as session:
            eft_cue_count = len((await app.db.get_eft_cues(session, current_db_user.id)).all())

        # Full conversation to provide to LLM
        messages = [
            # Conversation begins with system instructions message
            {
                "content": get_prompt("system_instructions"),
                "role": "system",
            },
            # Chatbot "provides" greeting with instructions for user
            {
                "content": get_prompt("assistant_greeting", eft_cue_target=app.eft_cue_target),
                "role": "assistant",
            },
            # Previous messages in conversation (unpack into array)
            *db_messages,
            # Timeframes progress
            {
                "content": get_prompt("system_timeframes", eft_cue_count=eft_cue_count, eft_cue_target=app.eft_cue_target),
                "role": "system",
            }
        ]

        # Instruct the model to end the conversation when the last questions are answered
        if eft_cue_count >= app.eft_cue_target:
            messages.append({
                "content":  get_prompt("system_last_cue"),
                "role": "system",
            })

    # Record chat interaction
    await app.db.record_user_event(current_db_user.id, "send_message", datetime.now(timezone.utc))

    # Get chat response from LLM
    async def llm_chat_request():
        llm_response_content = ""
        first_token = True
        async for token in app.llm_client.chat(messages):
            if first_token:
                # Record chat interaction
                await app.db.record_user_event(current_db_user.id, "first_token", datetime.now(timezone.utc))
                first_token = False
            llm_response_content += token
            yield json.dumps({"content": token}) + "\n"

        # Record chat interaction
        await app.db.record_user_event(current_db_user.id, "last_token", datetime.now(timezone.utc))

        # Add LLM response to DB
        async with app.db.async_session() as session, session.begin():
            timestamp = datetime.now(timezone.utc)
            await app.db.add_message(session, current_db_user.id, llm_response_content, "assistant", timestamp)

        # Send data to Qualtrics upon conversation completion
        if llm_response_content.strip().endswith("DONE"):
            # Start question extraction background task
            app.add_background_task(extract_question_answers, current_db_user.id)

            # Get EFT cues from database
            async with app.db.async_session() as session:
                eft_cues = await app.db.get_eft_cues(session, current_db_user.id)
                eft_cues = [c.content for c in eft_cues]

            # Submit EFT cues to Qualtrics
            await submit_extracted_cues(current_db_user, eft_cues)

        # Extract and store EFT cues if found
        if (eft_cue_match := eft_cue_pattern.search(llm_response_content.strip())) is not None:
            # Get cue content from match object and replace any surrounding quotes
            eft_cue_content = eft_cue_match.group(0).strip('"')

            # Extract timeframe from cue using capturing groups 3 and 4
            eft_timeframe = standardize_timeframe(eft_cue_match.group(3) + eft_cue_match.group(4))

            # Add EFT cue to database
            async with app.db.async_session() as session, session.begin():
                await app.db.upsert_eft_cue(session, current_db_user.id, eft_cue_content, eft_timeframe)
            # Count EFT cues in database
            async with app.db.async_session() as session:
                eft_cues = (await app.db.get_eft_cues(session, current_db_user.id)).all()
                eft_cue_count = len(eft_cues)

            # Yield extracted cue and progress as token to client
            eft_cue_response = {
                "content": "",
                "eft_cue": eft_cue_content,
                "eft_cues": [c.content for c in eft_cues],
                "progress": {
                    "eft_cue_count": eft_cue_count,
                    "eft_cue_target": app.eft_cue_target,
                }
            }
            yield json.dumps(eft_cue_response) + "\n"

    # application/x-ndjson is for newline-delimited JSON objects
    return llm_chat_request(), 200, {"Content-Type": "application/x-ndjson"}

def standardize_timeframe(timeframe: str):
    # Split the timeframe into words
    words = timeframe.split()
    # Replace written numbers with numeric equivalents
    standardized_words = [written_to_numeric.get(word, word) for word in words]
    # Join the words back into a string
    standardized_timeframe = ' '.join(standardized_words)

    return standardized_timeframe

async def extract_question_answers(user_id):
    # Get previous conversation messages from database
    async with app.db.async_session() as session:
        db_messages = await app.db.get_messages(session, user_id)
        db_messages = [m.to_dict() for m in db_messages]

    # Full conversation to provide to LLM
    messages = [
        *db_messages,
        {
            "content": get_prompt("system_extract_ratings"),
            "role": "system"
        }
    ]

    # Get chat response from LLM
    llm_response_content = await app.llm_client.chat_no_stream(messages)

    # Store question responses in database
    async with app.db.async_session() as session, session.begin():
        await app.db.update_user(session, user_id, ratings=llm_response_content)


@app.route("/api/submit_usability_assessment", methods=["POST"])
@login_required
async def submit_usability_assessment():
    current_db_user = await current_user.db_user
    async with app.db.async_session() as session, session.begin():
        # Get assessment results
        try:
            request_data = await request.get_json()
        except KeyError:
            return api_error("Missing assessment submission", code=400)

        # Store assessment response in database
        assessment_responses = json.dumps(request_data)
        await app.db.update_user(session, current_db_user.id, usability_assessment=assessment_responses)

        return {}


# ********** Error Handler / Templates **********

def api_error_generic(message: str, details: str, code: int=500):
    """
    JSON response template for detailing a generic error.

    Parameters:
    - message (str): A title or short error summary message
    - details (str): Extra details about the error
    - code (int): The associated HTTP status code (default is 500)
    """
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details,
        }
    }, code

def api_error_missing_parameters(missing_parameters: List[str]):
    """
    JSON response template for an error when missing required request parameters.

    The error details will include a comma-whitespace-separated (", ") list of the
    missing JSON parameter keys.

    Parameters:
    - missing_parameters (List[str]): A list of the missing parameter keys
    """
    return api_error_generic(
        "Missing required parameters",
        ", ".join(missing_parameters),
        code=400,
    )

def api_error_exception(e: Exception, code: int=500):
    """
    JSON response template for an error caused by an exception.

    Parameters:
    - e (Exception): The exception causing the error
    - code (int): The associated HTTP status code (default is 500)
    """
    return api_error_generic(
        str(type(e).__name__),
        str(e),
        code=code,
    )

@app.errorhandler(Exception)
async def handle_exception(e: Exception):
    """
    Handler for any uncaught exceptions in the app.

    Exceptions and their tracebacks are logged as an error, and a JSON error response is
    returned to the client. HTTP errors will not be processed and are instead passed
    through to the client.

    Parameters:
    - e (Exception): The uncaught exception
    """
    # Pass through HTTP errors
    if isinstance(e, HTTPException):
        return e
    # Log exception and traceback
    app.logger.error("Uncaught exception")
    for line in format_exception(type(e), e, e.__traceback__):
        app.logger.error(line.rstrip("\n"))
    # Return JSON response
    return api_error_exception(e)


# ********** App Initialization / Cleanup **********

def ensure_storage_path():
    """
    Ensures the existence of the app's storage directory.

    This function will create the app's storage directory and any necessary parent
    directories if they do not exist. If it cannot be created, or the path already exists
    in the filesystem but is not a directory, the appropriate error will be raised.
    """
    Path(get_storage_path()).mkdir(parents=True, exist_ok=True)

def generate_secret_key(length: int=64) -> str:
    """
    Generates a cryptographically secure random string suitable for use as a secret key.

    Parameters:
        length (int): The length of the secret key (default is 64)

    Returns:
        str: A cryptographically secure random string of specified length
    """
    return secrets.token_hex(length)

def ensure_secret_key():
    """
    Ensures the existence of the app's secret key.

    This function attempts to read an existing key from the file `secret.key` in the
    app's storage directory. If reading fails, it generates a new key and writes it to
    the file.

    The app's secret key is used during authentication for securely signing session
    authentication cookies.

    See Also:
    - https://quart.palletsprojects.com/en/latest/reference/source/quart.app.html#quart.app.Quart.secret_key
    - https://flask.palletsprojects.com/en/latest/config/#SECRET_KEY
    """
    secret_key_path = get_storage_path("secret.key")
    try:
        # Attempt to read existing secret key
        with open(secret_key_path, "r") as key_file:
            key = key_file.read().strip()
    except FileNotFoundError:
        # Generate and save new secret key
        with open(secret_key_path, "w") as key_file:
            key = generate_secret_key()
            key_file.write(key)
    # Set app's secret key
    app.secret_key = key

def initialize_llm():
    llm_client_type = os.getenv("LLM_CLIENT").lower()
    if "ollama" == llm_client_type:
        app.llm_client = OllamaClient(
            os.getenv("OLLAMA_ENDPOINT"),
            os.getenv("OLLAMA_MODEL"),
        )
    elif "azure-openai" == llm_client_type:
        app.llm_client = AzureOpenAIClient(
            os.getenv("AZURE_OPENAI_ENDPOINT"),
            os.getenv("AZURE_OPENAI_API_KEY"),
            os.getenv("AZURE_OPENAI_API_VERSION"),
            os.getenv("AZURE_OPENAI_MODEL"),
        )
    else:
        raise ValueError(f"Invalid LLM client '{llm_client_type}'")

def load_prompts():
    """
    Loads LLM prompts from the prompts directory in the app's storage.
    """
    try:
        prompts = {}
        prompts_directory = get_storage_path("prompts")
        for filename in os.listdir(prompts_directory):
            # Only consider .txt files
            if filename.endswith(".txt"):
                # Remove extension for prompt name
                prompt_name = os.path.splitext(filename)[0]
                # Read and store prompt contents
                with open(Path(prompts_directory, filename), "r") as prompt_file:
                    prompt_content = prompt_file.read()
                    prompts[prompt_name] = prompt_content
        # Store prompts dictionary
        app.prompts = prompts
    except:
        app.logger.error("Failed to system prompts!")
        # Re-raise exception to terminate app
        raise

async def register_users():
    """
    Registers user accounts as defined in `credentials.csv`.
    """
    try:
        credentials_file_path = get_storage_path("credentials.csv")
        with open(credentials_file_path, "r") as credentials_file:
            # Read accounts as rows in CSV
            accounts = {}
            reader = csv.reader(credentials_file)
            for row in reader:
                if len(row) == 2:  # Ensure each row has a username and password
                    username, password = row
                    accounts[username] = password
                else:
                    app.logger.warning(f"Invalid row {str(row)} in CSV. Skipping...")
            # Register read accounts
            await app.auth.register_multiple(accounts)
    except FileNotFoundError:
        # Do nothing if file does not exist
        pass
    except DuplicateUserError:
        # Duplicate accounts, forgot to remove credentials file?
        app.logger.error("Attempted to register duplicate accounts, was `credentials.csv` removed after importing? Leaving this file on disk presents a security risk!")
        # Re-raise exception to terminate app
        raise

@app.before_serving
async def app_initialize():
    """
    Initialization method for before the app starts serving requests.

    Performs the following tasks:
    1. Load configuration values from the `.env` file
    2. Ensures the existence of the app's storage path and secret key
    3. Initializes the configured SQL database connection
    4. Initializes the database user authenticator
    5. Initializes the QuartAuth instance for request authentication
    6. Initializes the configured LLM client
    7. Loads the system prompts from the `prompts` directory

    Raises:
        ValueError: If the specified LLM client type is not recognized.
    """
    # 1. Load config values from .env file
    load_dotenv()
    app.eft_cue_target = int(os.getenv("EFT_CUE_TARGET"))

    # 2. Ensure app storage path and secret key exist
    ensure_storage_path()
    ensure_secret_key()

    # 3. Initialize SQL database connection
    app.db = Database(os.getenv("DATABASE_URL"))
    await app.db.begin()

    # 4. Initialize DB user authenticator
    app.auth = Authenticator(app.db)

    # 5. Initialize QuartAuth
    auth_manager = QuartAuth()
    auth_manager.user_class = AuthUser
    auth_manager.init_app(app)

    # 6. Initialize LLM client
    initialize_llm()

    # 7. Load system prompts
    load_prompts()

    # 8. Register accounts from credentials.csv
    await register_users()

@app.after_serving
async def app_cleanup():
    """
    Cleanup method for after the app is done serving requests.

    Closes the connection to the configured SQL database.
    """
    await app.db.close()

@app.route("/", defaults={"path": ""})
@app.route("/<path:path>")
async def serve(path: str):
    """
    Serves the static build files generated from React.

    If a specific path is provided and the corresponding file exists in the static
    folder, it serves that file. Otherwise, serves `index.html`.

    Parameters:
    - path (str): The path to the static file.

    See Also:
    - https://stackoverflow.com/a/45634550
    """
    if path != "" and Path(app.static_folder, path).exists():
        return await send_from_directory(app.static_folder, path)
    else:
        return await send_from_directory(app.static_folder, "index.html")


# ********** Database Exporting **********

async def export_database():
    """
    Exports the SQL database's contents to files in JSON format.

    Files will be placed in an `export` folder inside the app's storage directory. A
    separate folder will be created for each registered user, which should each contain
    four JSON files:

    - `account.json`: Conversation-unrelated user info such as the login and survey IDs
    - `messages.json`: All messages from a user's conversation with the chatbot
    - `eft_cues.json`: Extracted EFT cues from a user's chatbot interaction
    - `events.json`: List of each logged event from this user

    The file structure should be similar to the following:

    ```
    export/
    ├── USER_ID_1
    │   ├── account.json
    │   ├── eft_cues.json
    │   ├── events.json
    │   └── messages.json
    ├── USER_ID_2
    │   └── ...
    └── ...
    ```
    """
    # Load config values from .env file
    load_dotenv()

    # Create export directory
    ensure_storage_path()
    export_directory = get_storage_path("export")
    export_directory.mkdir(parents=True, exist_ok=True)

    # Initialize SQL database connection
    db = Database(os.getenv("DATABASE_URL"))
    await db.begin()

    async with db.async_session() as session:
        users = await db.get_all_users(session)
        for user in users:
            # User-specific export directory
            user_export_directory = Path(export_directory, user.id)
            user_export_directory.mkdir(parents=True, exist_ok=True)

            # Write user account data
            account_file_path = Path(user_export_directory, "account.json")
            with open(account_file_path, "w") as account_file:
                account_file.write(json.dumps(user.to_dict()))
            
            # Write conversation messages
            messages_file_path = Path(user_export_directory, "messages.json")
            with open(messages_file_path, "w") as messages_file:
                messages = await db.get_messages(session, user.id)
                messages_file.write(json.dumps([m.to_dict() for m in messages]))

            # Write extracted EFT cues
            eft_cues_file_path = Path(user_export_directory, "eft_cues.json")
            with open(eft_cues_file_path, "w") as eft_cues_file:
                eft_cues = await db.get_eft_cues(session, user.id)
                eft_cues_file.write(json.dumps([c.to_dict() for c in eft_cues]))

            # Write extracted rating values
            if user.ratings is not None:
                ratings_file_path = Path(user_export_directory, "ratings.json")
                with open(ratings_file_path, "w") as ratings_file:
                    ratings_file.write(user.ratings)

            # Write event log
            events_file_path = Path(user_export_directory, "events.json")
            with open(events_file_path, "w") as events_file:
                events = await db.get_events(session, user.id)
                events_file.write(json.dumps([e.to_dict() for e in events]))

            # Write usability assessment responses
            if user.usability_assessment is not None:
                usability_file_path = Path(user_export_directory, "usability.json")
                with open(usability_file_path, "w") as usability_file:
                    usability_file.write(user.usability_assessment)


# ********** App Entrypoints **********

def run() -> None:
    app.run()

def export() -> None:
    import asyncio
    asyncio.run(export_database())
