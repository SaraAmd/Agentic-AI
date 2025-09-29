from scrubadubdub import Scrub
# Specify the path to your text file
file_path = 'info.txt'

# Open the file in read mode ('r')
scrubber = Scrub()
with open(file_path, 'r') as file:
    # Read the contents of the file
    file_contents = file.read()
    scrubbed_text = scrubber.scrub(file_contents)
    

# Print the contents of the file
print(scrubbed_text)

