MAIN = main.py
MAP = tests/valid_maps/easy/01_linear_path.txt
PY = python3


#------------COLORS
GREEN = \033[1;92m
RED = \033[1;91m
BLUE = \033[94m
CYAN = \033[96m
ORANGE = \033[38;5;208m
BOLD = \033[1m
RESET = \033[0m # resets all terminal colors and text styles back to their default normal state.

#------------TOOLS



#------------FLAGS



# ------------COMMANDS

# /*
# ** INSTALL
# ** Install project dependencies using pip, uv, pipx, or any other package
# ** manager of your choice.
# */
install:
	pip install -r requirements.txt


run:
	@echo "Running $(BOLD)'$(MAIN)'$(RESET)with $(BOLD)$(MAP)$(RESET)"
	$(PY) $(MAIN) $(MAP)


# /*
# ** DEBUG
# ** Run the main script in debug mode using Python’s built-in debugger (e.g.,
# ** pdb).
# */

# /*
# ** CLEAN
# ** Remove temporary files or caches (e.g., __pycache__, .mypy_cache) to
# ** keep the project environment clean.
# */

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf __pycache__ .mypy_cache
	rm -rf */__pycache__ */.mypy_cache


# /*
# ** FCLEAN
# ** CLEAN + Remove vitual environment
# */

# /*
# ** LINT
# ** Execute the commands flake8 . and mypy . --warn-return-any
# ** --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs
# ** --check-untyped-defs
# */

lint:
	@status=0; \
	echo "$(RED)=== flake8 ===$(RESET)"; \
	$(PY) -m flake8 main.py src/ || status=1; \
	echo ""; \
	echo "$(RED)\n=== mypy ===$(RESET)"; \
 	$(PY) -m mypy main.py src/ \
	--warn-return-any --warn-unused-ignores --ignore-missing-imports \
	--disallow-untyped-defs --check-untyped-defs || status=1; \
	exit $$status


lint-strict:
	@status=0; \
	echo "$(RED)=== flake8 ===$(RESET)"; \
	$(PY) -m flake8 main.py src/ || status=1; \
	echo ""; \
	echo "$(RED)\n=== mypy ===$(RESET)"; \
 	$(PY) -m mypy main.py src/ \
	--strict --warn-return-any --warn-unused-ignores --ignore-missing-imports \
	--disallow-untyped-defs --check-untyped-defs || status=1; \
	exit $$status

#------------ADDITIONAL COMMANDS

parse:
	clear
	@echo "$(GREEN) Parsing files....$(RESET)"
	$(PY) main.py tests/invalid_maps/invalid_files/new_parser.txt
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf __pycache__ .mypy_cache
	rm -rf */__pycache__ */.mypy_cache


.PHONY: run, clean, lint, lint-strict, parse
