# ------------COLORS
GREEN = \033[1;92m
RED = \033[1;91m
BLUE = \033[94m
CYAN = \033[96m
ORANGE = \033[38;5;208m
YELLOW = \033[93m
# ------------FORMATS
BOLD = \033[1m
RESET = \033[0m

# ------------TOOLS
PY = python3
MAIN = flyin.py
MAP ?= maps/easy/01_linear_path.txt
MAP_DIR ?= maps
VENV = .venv

# ------------FLAGS
FLAGS = --warn-return-any \
	--warn-unused-ignores \
	--ignore-missing-imports \
	--disallow-untyped-defs \
	--check-untyped-defs

DETAILS = --details

# ------------COMMANDS

help:
	@printf "$(YELLOW)$(BOLD)Available Commands:$(RESET)\n\n"
	@printf "$(GREEN)  %-18s$(RESET) %s\n" "help" "Display available commands"
	@printf "$(GREEN)  %-18s$(RESET) %s\n" "install" "Install project dependencies"
	@printf "$(GREEN)  %-18s$(RESET) %s\n" "run" "Run a single map"
	@printf "$(GREEN)  %-18s$(RESET) %s\n" "debug" "Run the simulation with pdb"
	@printf "$(GREEN)  %-18s$(RESET) %s\n" "clean" "Remove Python caches"
	@printf "$(GREEN)  %-18s$(RESET) %s\n" "fclean" "Remove Python caches and virtual environment"
	@printf "$(GREEN)  %-18s$(RESET) %s\n" "lint" "Run flake8 and mypy with required flags"
	@printf "$(GREEN)  %-18s$(RESET) %s\n" "lint-strict" "Run flake8 and mypy in strict mode"
	@printf "$(GREEN)  %-18s$(RESET) %s\n" "run-details" "Run a single map with detailed output"
	@printf "$(GREEN)  %-18s$(RESET) %s\n" "run-all" "Run all maps with full output"
	@printf "$(GREEN)  %-18s$(RESET) %s\n" "run-all-summary" "Display total turns or failure for all maps"
	@printf "\n$(YELLOW)$(BOLD)Usage Examples:$(RESET)\n\n"
	@printf "  make run MAP=maps/easy/01_linear_path.txt\n"
	@printf "  make run-all MAP_DIR=maps/easy\n"
	@printf "  make run-all-summary MAP_DIR=maps/hard\n\n"


install:
	@printf "Installing project dependencies...\n"
	@$(PY) -m pip install -r requirements.txt


run:
	@printf "Running: $(BOLD)$(PY) $(MAIN) $(CYAN)$(MAP)$(RESET)\n"
	@$(PY) $(MAIN) "$(MAP)"


debug:
	@printf "Running: $(BOLD)$(PY) -m pdb $(MAIN) $(CYAN)$(MAP)$(RESET)\n\n"
	@$(PY) -m pdb $(MAIN) "$(MAP)"


clean:
	@printf "Removing Python cache directories...\n"
	@find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	@find . -type d -name ".mypy_cache" -prune -exec rm -rf {} +
	@printf "$(GREEN)Cleanup completed.$(RESET)\n"


fclean: clean
	@printf "Removing virtual environment: $(BOLD)$(VENV)$(RESET)\n"
	@rm -rf -- "$(VENV)"
	@printf "$(GREEN)Full cleanup completed.$(RESET)\n"


lint:
	@clear
	@status=0; \
	printf "=== flake8 ===\n"; \
	if $(PY) -m flake8 --extend-exclude=$(VENV) .; then \
		printf "$(GREEN)No problems found.$(RESET)\n"; \
	else \
		printf "$(RED)Linting failed.$(RESET)\n"; \
		status=1; \
	fi; \
	\
	printf "\n=== mypy ===\n"; \
	if $(PY) -m mypy $(FLAGS) .; then \
		printf "$(GREEN)No problems found.$(RESET)\n"; \
	else \
		printf "$(RED)Type checking failed.$(RESET)\n"; \
		status=1; \
	fi; \
	exit $$status


lint-strict:
	@clear
	@status=0; \
	printf "=== flake8 ===\n"; \
	if $(PY) -m flake8 .; then \
		printf "$(GREEN)No problems found.$(RESET)\n"; \
	else \
		printf "$(RED)Linting failed.$(RESET)\n"; \
		status=1; \
	fi; \
	\
	printf "\n=== mypy ===\n"; \
	if $(PY) -m mypy --strict .; then \
		printf "$(GREEN)No problems found.$(RESET)\n"; \
	else \
		printf "$(RED)Type checking failed.$(RESET)\n"; \
		status=1; \
	fi; \
	exit $$status


# ------------ADDITIONAL COMMANDS

run-details:
	@printf "Running: $(BOLD)$(PY) $(MAIN) $(DETAILS) $(CYAN)$(MAP)$(RESET)\n\n"
	@$(PY) $(MAIN) $(DETAILS) "$(MAP)"


run-all:
	@printf "Running all maps in $(BOLD)$(CYAN)$(MAP_DIR)$(RESET)\n"
	@find "$(MAP_DIR)" -type f -name "*.txt" -printf "%h\n"| sort -u | while read -r dir; do \
		printf "\n$(BOLD)$(CYAN)>>>>>>>>>>>>>>> %s $(RESET)\n\n" "$$dir"; \
		for file in "$$dir"/*.txt; do \
			printf "$(BOLD)——————————————— %s $(RESET)\n" "$$(basename "$$file")"; \
			\
			output=$$($(PY) $(MAIN) "$$file"); \
			status=$$?; \
			\
			printf "%s\n" "$$output"; \
			\
			if [ "$$status" -eq 0 ]; then \
				turns=$$(printf "%s" "$$output" | awk 'END {print NR}'); \
				printf "$(YELLOW)$(BOLD)Total turns: %s$(RESET)\n" "$$turns"; \
			fi; \
			\
			printf "\n"; \
		done; \
	done


run-all-summary:
	@printf "Running all maps in $(BOLD)$(CYAN)$(MAP_DIR)$(RESET) (summary mode)\n"
	@find "$(MAP_DIR)" -type f -name "*.txt" -printf "%h\n"| sort -u | while read -r dir; do \
		printf "\n$(BOLD)$(CYAN)>>>>>>>>>>>>>>> %s $(RESET)\n\n" "$$dir"; \
		for file in "$$dir"/*.txt; do \
			printf "%-45s" "$$(basename "$$file")"; \
			\
			output=$$($(PY) $(MAIN) "$$file" 2>/dev/null); \
			status=$$?; \
			\
			if [ "$$status" -eq 0 ]; then \
				turns=$$(printf "%s" "$$output" | awk 'END {print NR}'); \
				printf "$(YELLOW)$(BOLD)Total turns: %s$(RESET)\n" "$$turns"; \
			else \
				printf "$(RED)$(BOLD)FAILED$(RESET)\n"; \
			fi; \
		done; \
	done; \
	printf "\n"


.PHONY: help install run debug clean fclean lint lint-strict \
	run-details run-all run-all-summary
