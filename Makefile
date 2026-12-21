#------------COLORS
GREEN = \033[1;92m
RED = \033[1;91m
BLUE = \033[94m
CYAN = \033[96m
ORANGE = \033[38;5;208m
BOLD = \033[1m
RESET = \033[0m # resets all terminal colors and text styles back to their default normal state.


#------------TOOLS
MAIN = main.py
MAP ?= tests/maps/easy/01_linear_path.txt


#------------FLAGS
PY = python3
FLAGS= --warn-return-any \
	--warn-unused-ignores \
	--ignore-missing-imports \
	--disallow-untyped-defs \
	--check-untyped-defs

DETAILS = --details
# ------------COMMANDS

install:
	pip install -r requirements.txt


run:
	@echo "Running $(BOLD)'$(MAIN)'$(RESET)with $(BOLD)$(CYAN)$(MAP)$(RESET)"
	$(PY) $(MAIN) $(MAP)

details:
	@echo "Running $(BOLD)'$(MAIN)'$(RESET)with $(BOLD)$(CYAN)$(MAP)$(RESET)"
	$(PY) $(MAIN) $(DETAILS) $(MAP)


debug:
	$(PY) -m pdb $(MAIN) $(MAP)

# /*
# ** DEBUG
# ** Run the main script in debug mode using Python’s built-in debugger (e.g.,
# ** pdb).
# */


clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf __pycache__ .mypy_cache
	rm -rf */__pycache__ */.mypy_cache


# /*
# ** FCLEAN
# ** CLEAN + Remove vitual environment
# */


lint:
	clear
	@status=0; \
	echo "$(RED)=== flake8 ===$(RESET)"; \
	$(PY) -m flake8 main.py src/ || status=1; \
	echo ""; \
	echo "$(RED)\n=== mypy ===$(RESET)"; \
 	$(PY) -m mypy $(FLAGS) main.py src/ || status=1; \
	exit $$status


lint-strict:
	clear
	@status=0; \
	echo "$(RED)=== flake8 ===$(RESET)"; \
	$(PY) -m flake8 main.py src/ || status=1; \
	echo ""; \
	echo "$(RED)\n=== mypy ===$(RESET)"; \
 	$(PY) -m mypy --strict $(FLAGS) main.py src/ || status=1; \
	exit $$status


#------------ADDITIONAL COMMANDS

parse:
	clear
	@echo "$(GREEN) Parsing files....$(RESET)"
	$(PY) main.py tests/invalid_maps/invalid_files/new_parser.txt
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf __pycache__ .mypy_cache
	rm -rf */__pycache__ */.mypy_cache


.PHONY: install, run, debug, clean, lint, lint-strict, parse
