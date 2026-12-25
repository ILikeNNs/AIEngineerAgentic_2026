### The introduction

The following repository contains the code created for the AI Engineer Agentic course by Ed Donner in collaboration with Udemy.
Each subdirectory contains a different project:
1. **mydigitaltwin** contains code for my digital assistant which answers the questions about my education and career by checking against my resume. It also contains a tool that enables the chatting person to leave their personal details for contact purposes.
2. **financial_advisor** is, as the name suggests, a collection of agents helping to make financial decisions regarding a specified stock.
3. **autonomouscoder_crewai** is a collection of agents able to create simple web apps. The subdirectory also contains code for one such app created solely with the aid of the agents - a review aggregator, in `autonomouscoder_crewai/examples/review_app/`. (Running the crew writes its output to `sandbox/`, which is wiped on every run and not tracked by git.)
4. **GoogleCalendar_scheduler** is a LangChain agent that checks availability in Google Calendar and proposes events. Nothing is booked until a human approves the event or edits its title; rejected events are never created.

Setup and usage instructions are in the README of each subdirectory.

### Running the tests

The tests replace all external services with stubs, so they need no API keys and no project dependencies. With [uv](https://docs.astral.sh/uv/) installed, run this from the root of the repository:

```bash
uv run --no-project --with pytest python -m pytest
```
