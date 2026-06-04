# Dev targets for otel-a2a-relay-ansible-debug. Routed through `ward exec`
# (the contributor-facing cli-guard gate); see .ward/ward.yaml. Each target
# carries a `## desc` auto-help comment that ward lint keeps in sync with the
# verb description.

.PHONY: deps check help

help: ## List available targets.
	@grep -E '^[a-z0-9-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  %-10s %s\n",$$1,$$2}'

deps: ## Install dependencies from the Brewfile (idempotent).
	ward pkg brew bundle

check: ## Verify dependencies are satisfied without installing.
	ward pkg brew bundle check
