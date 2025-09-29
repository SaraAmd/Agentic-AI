import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path


# Minimum dependency versions
minimum_versions = {
    # Python 3.9 is installed on rlogin servers and is the lowest common version between
    # the machines used in development. SQLAlchemy requires 3.7+, Quart and Quart-Auth
    # require 3.8+ so this is a safe choice.
    "Python": "3.9",
    # Poetry 1.7.1 was the latest version available when development started and first
    # used for managing dependencies.
    "Poetry": "1.7.1",
    # Node.js 20.x.x was the current latest LTS release.
    "Node.js": "20.12.2",
    "npm": "10.5.0",
    #
    "GNU Make": "4.3",
    # Most modern versions of Docker should work, these were notable milestone releases
    # around the time this project was started.
    "Docker": "25.0.0",
    "Docker Compose": "2.24.0",
}

# Location of this script must be known to run Poetry and npm commands from the correct
# directories. When the script is run from the interactive Python interpreter,
# sys.argv[0] will be empty, so a placeholder must be used instead to reference the
# current working directory.
# https://stackoverflow.com/a/25949428
script_directory = os.path.dirname(os.path.realpath(sys.argv[0] or '-'))

# Sub-project directories
backend_directory = Path(script_directory, 'backend')
frontend_directory = Path(script_directory, 'frontend')


########## User Interface Functions ##########

def display_checkbox(state, message):
    # Checkmark Unicode symbol or x
    symbol = '\u2713' if state else 'x'
    print(f"[{symbol}] {message}")

def ask_yes_no_question(question, default=False):
    choices = 'Y/n' if default else 'y/N'
    while True:
        user_input = input(f"{question} [{choices}]\n:").strip().lower()
        if user_input in {'y', 'yes'}:
            return True
        elif user_input in {'n', 'no'}:
            return False
        elif user_input == '':
            return default

        print("Invalid input. Please enter 'Y' for yes or 'N' for no.")

def ask_multiple_choice_question(question, choices):
    while True:
        print(question + "\n")
        for index, choice in enumerate(choices, start=1):
            print(f"{index}. {choice}")

        user_input = input("\n:").strip()

        if user_input.isdigit():
            choice_index = int(user_input) - 1
            if 0 <= choice_index < len(choices):
                return choices[choice_index]

        print(f"Invalid input. Please enter a number {1}-{len(choices)}.")


########## Dependency Version Verification ##########

def display_version_comparison(name, satisfied, current, minimum):
    symbol = '>=' if satisfied else '<'
    display_checkbox(satisfied, f"{name} {current} {symbol} {minimum}")

def display_version_missing(name, minimum):
    display_checkbox(False, f"{name} not found, {minimum}+ required")

def compare_versions(version1, version2):
    v1_parts = list(map(int, version1.split('.')))
    v2_parts = list(map(int, version2.split('.')))

    # Pad the shorter version with zeros
    max_len = max(len(v1_parts), len(v2_parts))
    v1_parts += [0] * (max_len - len(v1_parts))
    v2_parts += [0] * (max_len - len(v2_parts))

    for part1, part2 in zip(v1_parts, v2_parts):
        if part1 < part2:
            return -1
        elif part1 > part2:
            return 1

    return 0

def is_version_at_least(version, min_version):
    return compare_versions(version, min_version) >= 0

def verify_python_version():
    # Get current and minimum versions
    name = 'Python'
    current = platform.python_version()
    minimum = minimum_versions[name]
    # Check if current version satisfies minimum requirement
    satisfied = is_version_at_least(current, minimum)
    # Display and return status
    display_version_comparison(name, satisfied, current, minimum)
    return satisfied

# Semantic version regex pattern
version_pattern = re.compile(r'\d+(\.\d+)+')

def get_external_software_version(arguments):
    try:
        # Run the command and capture the output
        result = subprocess.run(arguments, capture_output=True, text=True, check=True)
        # Extract version number using regular expression
        if version_match := version_pattern.search(result.stdout):
            return version_match.group(0)
    except:
        # Command is not found or returned an error
        return None

def verify_external_software_version(name, arguments, installer=None):
    # Get current and minimum versions
    current = get_external_software_version(arguments)
    minimum = minimum_versions[name]

    # Check if software is missing
    if current is None:
        # Display status
        display_version_missing(name, minimum)
        # Check if installer is available
        if installer is None:
            return False
        # Ask user to install
        if not ask_yes_no_question(f"Would you like to install {name}?", default=True):
            return False
        # Run installer, verify again
        installer()
        return verify_external_software_version(name, arguments, installer)

    # Check if current version satisfies minimum requirement
    satisfied = is_version_at_least(current, minimum)
    # Display and return status
    display_version_comparison(name, satisfied, current, minimum)
    return satisfied


########## Requirements Installation ##########

def install_poetry():
    # Install Poetry using installer script
    result = subprocess.run(r"curl -sSL https://install.python-poetry.org | python3 -", shell=True)

    # Check subprocess return code
    if result.returncode != 0:
        print("Error: Poetry installation failed.")
        return

    # Installer sucessful, check if Poetry command is available
    if shutil.which('poetry') is not None:
        print("Poetry installed sucessfully.")
        return

    # Poetry command unavailable, check if ~/.local/bin is missing from $PATH
    local_bin_path = str(Path(os.getenv('HOME', '~'), '.local/bin'))
    if local_bin_path in os.getenv('PATH', ''):
        # Edge case, still possible and need to say something
        print(f"The Poetry installer completed successfully, but the `poetry` command could not be found. Please check your system configuration, and ensure that the directory containing the `poetry` executable is in your PATH environment variable.")
        return

    # ~/.local/bin is missing from $PATH, ask to fix
    if not ask_yes_no_question(f"The Poetry installer completed successfully, but the `poetry` command could not be found. Poetry is installed to `{local_bin_path}` by default, which is missing from your PATH environment variable. This can likely be fixed by running `export PATH=\"$HOME/.local/bin:$PATH\"` in the current shell or adding it to the appropriate shell configuration file, then sourcing the changes or reloading your shell. This file would typically be `~/.bashrc` for Bash users or `~/.zshenv` for Zsh users."):
        return

def install_nodejs():
    # Install Node Version Manager (NVM) using installer script
    result = subprocess.run(r"curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.7/install.sh | bash", shell=True)

    # Check subprocess return code
    if result.returncode != 0:
        print("Error: Node Version Manager installation failed.")
        return

    # Install Node.js 20.x.x using NVM
    result = subprocess.run(['nvm', 'install', '20'])

    # Check subprocess return code
    if result.returncode != 0:
        print("Error: Failed to install Node.js using NVM.")
        return

def install_docker():
    # https://docs.docker.com/engine/install/
    pass


########## Development Environment Setup ##########

def setup_development_environment():
    # Verify development software requirements
    print("Verify development software requirements...")
    requirements_satisfied = all([
        verify_python_version(),
        verify_external_software_version('Poetry', ['poetry', '--version'], install_poetry),
        verify_external_software_version('Node.js', ['node', '--version'], install_nodejs),
        verify_external_software_version('npm', ['npm', '--version']),
        verify_external_software_version('GNU Make', ['make', '--version']),
    ])

    # Software requirements not satisfied, require manual confirmation to continue
    if not requirements_satisfied:
        if not ask_yes_no_question("Development software requirements not satisfied. Would you like to continue anyways?"):
            return False

    # Verify development dependencies are installed
    print("Verify development dependencies are installed...")
    requirements_satisfied = all([
        verify_backend_dependencies(),
        verify_frontend_dependencies(),
    ])

    # Dependency installations not satisfied, require manual confirmation to continue
    if not requirements_satisfied:
        if not ask_yes_no_question("Development dependency requirements not satisfied. Would you like to continue anyways?"):
            return False

    # Setup completed
    return True

backend_operation_count_pattern = re.compile(r'\d+(?= \w+)')

def check_backend_dependencies():
    # Perform a dry run of `poetry install` and capture the output
    # https://stackoverflow.com/q/77094430
    result = subprocess.run(['poetry', 'install', '--dry-run', '--sync', '--no-ansi'], cwd=backend_directory, capture_output=True, text=True, check=True)

    # Check reported number of installs, updates, and removals
    for _ in range(3):
        # Extract package operation count using a regular expression
        backend_operation_match = backend_operation_count_pattern.search(result.stdout)
        backend_operation_count = int(backend_operation_match.group(0))
        if backend_operation_count != 0:
            return False

    # Poetry reports nothing to do
    return True

def verify_backend_dependencies():
    checkbox_message = "Backend dependencies installed"

    # Check if dependencies need installing
    dependencies_installed = check_backend_dependencies()
    display_checkbox(dependencies_installed, checkbox_message)
    # Return if dependencies are already installed
    if dependencies_installed:
        return True

    # Ask to install dependencies
    if not ask_yes_no_question("Would you like to install the backend's development dependencies?", default=True):
        return False

    # Install dependencies using Poetry, verify again
    subprocess.run(['poetry', 'install'], cwd=backend_directory, capture_output=True, text=True, check=True)
    return verify_backend_dependencies()

def check_frontend_dependencies():
    try:
        result = subprocess.run(['npm', 'ls'], cwd=frontend_directory, capture_output=True, text=True, check=True)
    except subprocess.CalledProcessError:
        # Running `npm ls` returns an error status code if there are unmet dependencies
        return False

    # Note: a better option would be to do parse the output of a dry run from running
    # `npm install`, but the output does not align with a real install for some unknown
    # reason. When running a real install, npm reports "up to date", but reports needing
    # to add packages on every dry run, so `npm ls` is the best remaining option :)

    # npm reports all packages installed
    return True

def verify_frontend_dependencies():
    checkbox_message = "Frontend dependencies installed"

    # Check if dependencies need installing
    dependencies_installed = check_frontend_dependencies()
    display_checkbox(dependencies_installed, checkbox_message)
    # Return if dependencies are already installed
    if dependencies_installed:
        return True

    # Ask to install dependencies
    if not ask_yes_no_question("Would you like to install the frontend's development dependencies?", default=True):
        return False

    # Install dependencies using npm, verify again
    subprocess.run(['npm', 'clean-install'], cwd=frontend_directory)
    return verify_frontend_dependencies()

def configure_development_environment():
    pass


########## Production Environment Setup ##########

def setup_production_environment():
    # Verify production software requirements
    print("Verify production software requirements...")
    requirements_satisfied = all([
        verify_external_software_version('Docker', ['docker', '--version'], install_docker),
        verify_external_software_version('Docker Compose', ['docker', 'compose', 'version']),
    ])

    # Software requirements not satisfied, require manual confirmation to continue
    if not requirements_satisfied:
        if not ask_yes_no_question("Production software requirements not satisfied. Would you like to continue anyways?"):
            return False

    # Setup completed
    return True

def configure_production_environment():
    pass


########## Main Entrypoint ##########

def main():
    try:
        # Development environment
        if ask_yes_no_question("Would you like to setup and configure the development environment?", default=True):
            if setup_development_environment():
                configure_development_environment()

        # Production environment
        if ask_yes_no_question("Would you like to setup and configure the production environment?", default=True):
            if setup_production_environment():
                configure_production_environment()

    except KeyboardInterrupt:
        print("\nInterrupted, exiting")

if __name__ == '__main__':
    main()
