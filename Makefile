# Build the docs with MkDocs and upload them to the sritd web space.
#
# sritd opens SSH only for the IP that logged in to admin.sritd.de, so
# "make deploy" runs sritd-login.py first. The script holds the login and is
# not in git (.gitignore): copy it next to this Makefile on every machine
# that deploys.

PYTHON ?= venv/bin/python
DEPLOY_TARGET ?= web8000@web01.sven-ruess.de:/html/docs.cmdbsyncer
# First Python that has requests, which sritd-login.py needs.
LOGIN_PYTHON ?= $(shell for p in $(PYTHON) python3; do $$p -c 'import requests' 2>/dev/null && echo $$p && break; done)

.PHONY: venv build login deploy

venv:            ## create venv with the pinned MkDocs requirements
	python3 -m venv venv
	venv/bin/pip install -r requirements.txt requests

build:           ## build site/
	$(PYTHON) -m mkdocs build

login:           ## open SSH on web01 for this machine's IP
	@test -f sritd-login.py || { echo "sritd-login.py missing, see Makefile header"; exit 1; }
	@test -n "$(LOGIN_PYTHON)" || { echo "no Python with requests, run make venv"; exit 1; }
	$(LOGIN_PYTHON) sritd-login.py
	@sleep 3

deploy: build login  ## build, log in, upload site/ to docs.cmdbsyncer
	scp -r site/* $(DEPLOY_TARGET)
