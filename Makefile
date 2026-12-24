PYTHON ?= python3
VENV := .repro-venv
RUN := $(VENV)/bin/python

.PHONY: table reproduce

# Main results table of the paper (no GPU)
table: $(VENV)/.ready
	$(RUN) -m eval.main_table

# Role results and the mid-project deck

reproduce: $(VENV)/.ready
	$(RUN) -m roles.train_roles
	$(RUN) -m eval.role_eval
	$(RUN) -m app.build_deck

$(VENV)/.ready: requirements.txt
	$(PYTHON) -m venv $(VENV)
	$(RUN) -m pip install --disable-pip-version-check -r requirements.txt
	touch $@
