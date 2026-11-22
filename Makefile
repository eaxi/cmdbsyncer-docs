# Build the docs with MkDocs and upload them to the sritd web space.
#
# sritd opens SSH only for the IP that logged in to admin.sritd.de, so
# "make deploy" runs sritd-login.py first. Its password comes from
# ~/.config/sritd.env (SRITD_PASS), the only part not in git.

PYTHON ?= venv/bin/python
DEPLOY_TARGET ?= web8000@web01.sven-ruess.de:/html/docs.cmdbsyncer

.PHONY: venv build login deploy

venv:            ## create venv with the pinned MkDocs requirements
	python3 -m venv venv
	venv/bin/pip install -r requirements.txt

build:           ## build site/
	$(PYTHON) -m mkdocs build

login:           ## open SSH on web01 for this machine's IP
	python3 -I sritd-login.py
	@sleep 3

deploy: build login  ## build, log in, upload site/ to docs.cmdbsyncer
	scp -r site/* $(DEPLOY_TARGET)
