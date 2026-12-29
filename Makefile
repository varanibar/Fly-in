#------------COLORS
GREEN = \033[1;92m
RED = \033[1;91m
BLUE = \033[94m
CYAN = \033[96m
ORANGE = \033[38;5;208m
YELLOW = \033[93m
BOLD = \033[1m
RESET = \033[0m # resets all terminal colors and text styles back to their default normal state.


#------------TOOLS
MAIN = flyin.py
MAP ?= maps/easy/01_linear_path.txt
MAP_DIR ?= maps


#------------FLAGS
PY = python3
FLAGS = --warn-return-any \
	--warn-unused-ignores \
	--ignore-missing-imports \
	--disallow-untyped-defs \
	--check-untyped-defs

DETAILS = --details

# ------------COMMANDS

install:
	pip install -r requirements.txt

run:
	@echo "Running: $(BOLD)$(PY) $(MAIN)$(RESET)$(BOLD)$(CYAN)$(MAP)$(RESET)"
	@$(PY) $(MAIN) $(MAP)


run-details:
	@echo "Running: $(BOLD)$(PY) $(MAIN) $(DETAILS)$(RESET)$(BOLD)$(CYAN)$(MAP)$(RESET)\n"
	@$(PY) $(MAIN) $(DETAILS) $(MAP)

debug:
	$(PY) -m pdb $(MAIN) $(MAP)

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf __pycache__ .mypy_cache
	rm -rf */__pycache__ */.mypy_cache

# /*
# ** FCLEAN
# ** CLEAN + Remove vitual environment
# */


lint:
	@clear
	@status=0; \
	echo "=== flake8 ==="; \
	if $(PY) -m flake8 $(MAIN) src/; then \
		echo "$(GREEN)No problems found.$(RESET)"; \
	else \
		echo "$(RED)Linting failed.$(RESET)"; \
		status=1; \
	fi; \
	echo "\n=== mypy ==="; \
	if $(PY) -m mypy $(FLAGS) $(MAIN) src/; then \
		echo "$(GREEN)No problems found.$(RESET)"; \
	else \
		echo "$(RED)Type checking failed.$(RESET)"; \
		status=1; \
	fi; \
	exit $$status



lint-strict:
	@clear
	@status=0; \
	echo "=== flake8 ==="; \
	if $(PY) -m flake8 $(MAIN) src/; then \
		echo "$(GREEN)No problems found.$(RESET)"; \
	else \
		echo "$(RED)Linting failed.$(RESET)"; \
		status=1; \
	fi; \
	echo "\n=== mypy ==="; \
	if $(PY) -m mypy --strict $(FLAGS) $(MAIN) src/; then \
		echo "$(GREEN)No problems found.$(RESET)"; \
	else \
		echo "$(RED)Type checking failed.$(RESET)"; \
		status=1; \
	fi; \
	exit $$status


#------------ADDITIONAL COMMANDS

parse:
	clear
	@echo "$(GREEN) Parsing files....$(RESET)"
	$(PY) $(MAIN) tests/invalid_maps/invalid_files/new_parser.txt
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf __pycache__ .mypy_cache
	rm -rf */__pycache__ */.mypy_cache

test:
	@find "$(MAP_DIR)" -type f -name "*.txt" | sort | while read -r file; do \
		echo "$(BOLD)—————— $$file ——————$(RESET)"; \
		$(PY) $(MAIN) "$$file" | awk '{print} END {print "$(YELLOW)$(BOLD)Total turns:", NR, "\n$(RESET)"}'; \
	done

test-compact:
	@find "$(MAP_DIR)" -type f -name "*.txt" -printf "%h\n"| sort -u | while read -r dir; do \
		printf "\n$(BOLD)$(CYAN)====== $$dir ======$(RESET)\n"; \
		for file in "$$dir"/*.txt; do \
			printf "%-45s" "$$(basename "$$file")" ; \
			output=$$($(PY) $(MAIN) "$$file" 2>/dev/null); \
			status=$$?; \
			if [ "$$status" -eq 0 ]; then \
				printf "%s" "$$output" | awk 'END {print "$(YELLOW)$(BOLD)Total turns:", NR, "$(RESET)"}'; \
			else \
				echo "$(RED)FAILED$(RESET)"; \
			fi; \
		done; \
	done

.PHONY: install, run, debug, clean, lint, lint-strict, parse, test
