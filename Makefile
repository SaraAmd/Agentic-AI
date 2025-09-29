# Declare phony targets to ensure these targets are always run, regardless of file names
# https://www.gnu.org/software/make/manual/html_node/Phony-Targets.html
.PHONY: backend frontend docker-build docker-export clean

# Targets:
#	- all: Builds the `eft-website` Docker image and the necessary frontend/backend files.
#	- backend: Generates `requirements.txt` from the backend's Poetry dependencies.
#	- frontend: Builds static React files for the website frontend.
#	- docker-build: Builds the `eft-website` Docker image, without automatically building the frontend/backend.
#	- docker-export: Exports the saved `eft-website` Docker image to `eft-website.tar`, deleting the existing file first if necessary.
# 	- clean: Removes `requirements.txt`, React build files, and `eft-website.tar`.

# Docker image variables
IMAGE_NAME := eft-website
TAG := $(shell date +'%Y-%m-%d')

# Default target to build backend, frontend, then Docker image
all: backend frontend docker-build

# Target to export backend's Python dependecies to `requirements.txt` using Poetry
backend:
	cd backend && poetry export -f requirements.txt --output requirements.txt

# Target to use npm to build static files from React app
frontend:
	cd frontend && npm run build

# Target to build the Docker image, then tag it with the current date and 'latest'
docker-build:
	sudo docker build -t $(IMAGE_NAME):$(TAG) .
	sudo docker image tag $(IMAGE_NAME):$(TAG) $(IMAGE_NAME):latest

# Target to export the Docker image to `$(IMAGE_NAME).tar`, removing any existing file first
docker-export:
	rm -f $(IMAGE_NAME).tar
	sudo docker image save $(IMAGE_NAME):latest -o $(IMAGE_NAME).tar
	sudo chown $(shell whoami) $(IMAGE_NAME).tar

# Target to clean generated build files
clean:
	rm -f backend/requirements.txt
	rm -rf frontend/build/
	rm -f $(IMAGE_NAME).tar
