# EFT AI Agent 


## Quickstart

For convenience, a quickstart script is provided to setup the project for development and/or production environments. It will check and install any required dependencies, and walk you through any necessary configuration. After cloning the repository, run `python3 quickstart.py` from the project's root directory.

## Development


### Requirements

- [Python 3.9+](https://www.python.org/downloads/)
- [Poetry 1.7.1+](https://python-poetry.org/docs/#installing-with-the-official-installer)
    - Using the official installer script is recommended, as this will install the latest version of Poetry.
    - Depending on your system configuration, it may be necessary to add `$HOME/.local/bin` to your `$PATH`, which can typically be done in your shell profile script. As an example, Bash users can add the line `export PATH=$PATH:$HOME/.local/bin` to the file `~/.bash_profile`.
- [Node.js 20.12.2+](https://nodejs.org/en/download/package-manager/)
    - Using the v20.X.X (LTS) release is recommended for the extended support provided.
- [npm 10.5.0+](https://nodejs.org/en/download/package-manager)
    - Node.js should automatically provide the appropriate version of npm once installed.
- [GNU Make 4.3+](https://www.gnu.org/software/make/)
    - GNU Make is included by default on many Linux distributions, and can typically be installed using your system's package manager if necessary. As an example, users on systems with APT as the package manager, such as Debian or Ubuntu, can install GNU Make with the command `apt install make`.

### Installing Dependencies

1. Navigate into the `backend` directory.
1. Install the Quart server's required dependencies using `poetry install`
1. Navigate into the `frontend` directory.
1. Install the React app's required dependencies using `npm install`

### Running Development Servers

Before running the development servers, be sure they are configured correctly. At minimum, the following configuration should be completed:

- Environment variables
- Language model prompts
- Credentials (if desired during development)

Check the [Configuration](#Configuration) section for specific instructions. After the necessary configuration is completed, the development servers can be run as follows:

- Quart: Run `poetry run start` inside the `backend` directory. The Quart development server runs on port 5000 by default.
- React: Run `npm run start` inside the `frontend` directory. The React development server runs on port 3000 by default.

Once both servers are running, the app should be available by viewing the React development server at http://localhost:3000/ in your browser. If developing on a remote server, it may be necessary to forward the development servers' ports to your local machine. Some IDEs will do this automatically, such as VS Code, though it can also be done manually in the SSH command used to connect to the development machine. Note that it may be desireable to run the forwarding command in a seprate terminal than the one used for work, as SSH may clutter the terminal with status messages. The following command is an example of how to forward both development servers' ports over an SSH connection. Be sure to replace the username and domain name as appropriate:

```bash
ssh -L 5000:localhost:5000 -L 3000:localhost:3000 user@example.domain.org
```

### Building

Once the appropriate dependencies have been installed, the project can be built using GNU Make. Several targets are available for building the project, and can be run with the command `make <target-name>`. The provided [`Makefile`](Makefile) includes:

- `all`: (Default) Builds the `eft-website` Docker image and the necessary frontend/backend files.
- `backend`: Generates `requirements.txt` from the backend's Poetry dependencies.
- `frontend`: Builds static React files for the website frontend.
- `docker-build`: Builds the `eft-website` Docker image, without automatically building the frontend/backend.
- `docker-export`: Exports the saved `eft-website` Docker image to `eft-website.tar` for use on another machine, deleting the existing file first if necessary.
- `clean`: Removes `requirements.txt`, React build files, and `eft-website.tar`.

If you wish to use the exported Docker image on another machine, it can be imported with the command (root privileges may be required):

```bash
sudo docker image load -i </path/to/eft-website.tar>
```

## Configuration

Most configuration is done through environment variables. These can either be set in a `.env` file during development, or from the Docker Compose configuration when running the project in production. See [`.env.template`](backend/.env.template) for a template file.

| Variable name             | Description |
| ------------------------- | ----------- |
| STORAGE_ROOT              | Path to the backend server's local storage
| DATABASE_URL              | URL of the SQL database to use
| EFT_CUE_TARGET            | The amount of EFT cues to generate for users
| LLM_CLIENT                | Name of the LLM client to use, either `ollama` or `azure-openai`
| OLLAMA_ENDPOINT           | URL of the Ollama API endpoint to use (subdirectories unsupported, see [Issue #113](https://github.com/ollama/ollama-python/issues/113))
| OLLAMA_MODEL              | Name of the Ollama model to use, also see [Ollama model library](https://github.com/ollama/ollama#model-library)
| AZURE_OPENAI_ENDPOINT     | URL of the Azure OpenAI REST API endpoint to use
| AZURE_OPENAI_API_KEY      | API key for accessing the Azure OpenAI API
| AZURE_OPENAI_API_VERSION  | Version of the OpenAI API to use, also see [REST API versioning](https://learn.microsoft.com/en-us/azure/ai-services/openai/reference#rest-api-versioning)
| AZURE_OPENAI_MODEL        | Name of the Azure OpenAI model to use
| QUALTRICS_ENDPOINT        | URL of the Qualtrics API endpoint to use
| QUALTRICS_API_KEY         | API key for accessing the Qualtrics API
| QUALTRICS_DIRECTORY_ID    | ID of the directory/pool for the mailing list used on Qualtrics
| QUALTRICS_MAILING_LIST_ID | ID of the mailing list to store contacts in on Qualtrics

When using the default configuration, the app expects a storage volume to be mounted at `/storage` inside the container. This volume stores the Quart server's secret key, the language model's system prompt, and the SQLite database file.

### Language Model Prompts

Prompts should placed in a `prompts` directory located inside the app's storage directory. These contain messages for the language model that instruct it to behave as desired, and can contain placeholders for dynamic information. System messages will be shown only to the language model, while "assistant" messages will appear to the user as though the chatbot wrote them. The app expects the following prompts to be present (list sorted by order of appearance in conversation):

- `system_instructions.txt`: The system message present at the top of every conversation the language model processes. This message should indicate what assistant the model is acting as and contain instructions for the model to follow.
- `assistant_greeting.txt`: The assistant message presented to the user at the beginning of every conversation. This message will appear to have come from the chatbot and should contain instructions for the user to follow, as well as examples that help both the user and chatbot understand how the interaction will proceed.
- `system_timeframes.txt`: This message reminds the chatbot of the user's current progress, indicating which timeframes cues have been generated for. It will always appear to the language model as the last message in a conversation, only ever followed by the instructions in `system_last_cue.txt`.
- `system_last_cue.txt`: The system message sent to the language model only once the last EFT cue has been generated. It should inform the model how to end the conversation, which is by suffixing the last message with "DONE" after the user finishes the necessary remaining steps. It will appear to the language model as the last message in a conversation.


### UFW

When using UFW as a system firewall, connections to Docker containers are often not properly protected as the iptables Docker manages are fundamentally incompatible with those managed by UFW. This allows incoming connections to bypass UFW's rules and will inadvertently expose services running inside Docker containers to the outside network, an especially dangerous thing for Internet-facing machines. Common solutions include disabling Docker's iptables functionality, though this also removes Docker's ability to provide network management and isolation for containers.

The [ufw-docker](https://github.com/chaifeng/ufw-docker) project solves these issues by modifying one of UFW's configuration files to allow it to correctly protect Docker containers. It provides a script for modifying UFW's rules, which can be installed with (root privileges may be required):

```bash
sudo wget -O /usr/local/bin/ufw-docker https://github.com/chaifeng/ufw-docker/raw/master/ufw-docker
sudo chmod +x /usr/local/bin/ufw-docker
```

After installing the script, update UFW's rules by running `sudo ufw-docker install`, then run `sudo ufw reload` to load the changes (root privileges may be required). The nginx container used when running this project in production exposes the website on TCP ports 80 and 443 (HTTP and HTTPS). These ports can be exposed to the outside network with a command provided by ufw-docker (root privileges may be required):

```bash
sudo ufw-docker allow eft-website-nginx-1 80/tcp
sudo ufw-docker allow eft-website-nginx-1 443/tcp
```

Note that this UFW rule forwards incoming traffic to the appropriate ports on the nginx container. This means the rules will only work so long as the nginx container keeps the same IP address, which often is not the case if the container is recreated or the Docker daemon restarted. The Docker Compose configuration this project uses assigns the static IP `10.1.56.56` to the nginx container by default, so no extra work needs to be done.

### Networking Fixes

Docker comes pre-configured to assign addresses from the `172.17.0.0/12` subnet to its containers. On a machine connected to a network that also uses IP addresses in the same subnet (such as Virginia Tech's network), the system will ignore incoming external requests from these addresses, which may prevent access for some users. To avoid this, configure Docker to assign container IP addresses in an unused subnet by creating/editing the file `/etc/docker/daemon.json`:

```json
{
  "default-address-pools": [
    {"base": "10.1.0.0/16", "size": 24}
  ]
}
```

 After editing the configuration file, make sure to reload the Docker daemon, which can be done with `sudo systemctl restart docker` on machines using systemd.



| Command                                 | Description |
| --------------------------------------- | ----------- |
| `docker compose up -d`                  | Start all services in background (`-d` or `--detach`)
| `docker compose up`                     | Start all services in foreground (press `Ctrl`+`C` to exit and stop)
| `docker compose down`                   | Stop all services
| `docker compose restart <service-name>` | Restart a specific service defined in [`docker-compose.yml`](docker-compose.yml)

When services are running, the website should be available on the standard HTTP/HTTPS ports. By default, nginx is configured to serve the website over HTTPS and will redirect insecure HTTP connections when needed. If you are unable to access the website and have confirmed it is running, check that your server/network's firewall allows incoming traffic to TCP ports 80 and 443 (HTTP and HTTPS), and that it is directed to the nginx container. If the system is using UFW as the firewall, check the [Configuration: UFW](#UFW) section for instructions on how to fix this.

When changes are made to [`docker-compose.yml`](docker-compose.yml) or a new container image is available after building or importing, the currently running service containers can be recreated by running Docker Compose's `up` command again. If changes are made to other configuration files or the SQLite database file, it may be faster to restart a specific service's container instead.

## Exporting Data

The SQL database's contents can be exported to files in JSON format, which should be helpful if additional parsing/processing of user data is necessary.

When running the project in a development environment, the database can be exported with the command `poetry run export`. In a production environment using Docker Compose for deployment, Poetry is not available and a different command can be used instead:

```bash
sudo docker compose exec eft-website python3 . export
```

Files will be placed in an `export` folder inside the app's storage directory. A separate folder will be created for each registered user, which should each contain several JSON files:

- `account.json`: Conversation-unrelated user info such as the login and survey IDs
- `eft_cues.json`: Extracted EFT cues from a user's chatbot interaction
- `events.json`: List of each logged event from this user
- `messages.json`: All messages from a user's conversation with the chatbot
- `ratings.json`: Rating question responses extracted from a user's conversation
- `usability.json`: Usability assessment responses

The file structure should be similar to the following:

```
export/
├── USER_ID_1
│   ├── account.json
│   ├── eft_cues.json
│   ├── events.json
│   ├── messages.json
│   ├── ratings.json
│   └── usability.json
├── USER_ID_2
│   └── ...
└── ...
```

After exporting the data, it may be necessary to view or process the raw data of a specific user. Raw JSON data can be difficult to work with directly, so a few convenience scripts are provided in the [`scripts`](scripts) directory. Any of these scripts can be run from the project's root directory using `python3 ./scripts/<script-name.py> <arguments...>`. More information is provided about each script and its arguments in the following sections.

### Processing Exported Messages

#### Manually Extract EFT Cues

The `extract_eft_cues.py` script can manually extract EFT cues from a conversation using the same method as the Quart server. A conversation is read from the provided file (such as an exported `messages.json`), and the extracted cues will be written to a new JSON file at the second provided path.

Usage:

```bash
extract_eft_cues.py </path/to/messages.json> </path/to/eft_cues.json>
```

#### View Messages or Cues

- `view_eft_cues.py`: View EFT cues extracted from a conversation, displaying timeframes and cue contents. Takes the path to an `eft_cues.json` file as an argument.
- `view_messages.py`: View an exported conversation, displaying roles, timestamps, and message contents. Takes the path to a `messages.json` file as an argument.

### Processing Event Timestamps

Events logged by the server can offer insight on how long the configured language model takes to start and/or finish generating a response. It may be helpful to visualize these durations, which can be done in spreadsheet software such as Microsoft Excel. Before importing this data, it may be necessary to convert it to a more appropriate format like CSV.

#### Converting Message Event Data

The `process_message_events.py` script can process the message generation timestamps in an exported `events.json` file and output more meaningful data in CSV format for use in spreadsheet software. The converted data will be written to a suffixed filename next to the original. As an example, using a file named `events.json` as input will create an output file named `events_duration.csv`.

Usage:

```bash
process_message_events.py </path/to/events.json>
```

The resulting data will have two output columns: `first_token_delay` and `last_token_delay`. These columns represent the time between the initial chat request being sent to the language model and the first/last response tokens being received. The difference between these columns should represent the time the language model spent generating a response (excluding the first token). The CSV data can then be imported into a spreadsheet program and visualized with a bar or column chart.




#### Scripts


To measure the cost per  participant:


python3 pricing.py <events.json> <system_message.txt> <first_assistant_message.txt>


For example for a user with ID number 239:


 python3 pricing.py /home/sareh/eft-website/production/storage/export/Seale239/messages.json /home/sareh/eft-website/production/storage/prom
pts/system_instructions.txt /home/sareh/eft-website/production/storage/prompts/assistant_greeting.txt

**The code outputs:**

**Total prompt tokens (input)**: The number of tokens sent to the model as input. This includes:
The system message, The initial assistant message, All user and assistant messages seen so far (repeated as context with every new user message)

**Total completion tokens (output)**: The number of tokens generated by the model (assistant responses).

**Total tokens used**: The sum of input and output tokens. This is the total number of tokens processed by the API.

**total price is:** The estimated dollar cost for using the OpenAI API based on current pricing:

$0.0104 per 1,000 input tokens

$0.0312 per 1,000 output tokens

To measure the interaction time with the chatbot:

python timing.py <events.json>


python3 timing.py /eft-website/production/storage/export/Seale204/events.json


To convert the messages.json into a txt file

python3 FormatDialouge.py <messages.json> <outputfile.txt> <assistant_greeting.txt>

For example for use with ID 107:

python3 FormatDialouge.py /eft-website/production/storage/export/Seale107/messages.json dialogue100.txt /eft-website/production/storage/prompts/assistant_greeting.txt

It creates txt file with the name dialogue107.txt

To run the valuation pipeline, run the eval.py with the following arguments:


python3 eval.py <path/to/eft_cues.json> <userID>


For example for a user with ID number 201:


python3 eval.py /eft-website/production/storage/export/Seale201/eft_cues.json 201
