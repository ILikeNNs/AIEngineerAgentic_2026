### Summary

This subdirectory contains code for a scheduling agent built with LangChain and integrated with Google Calendar. The agent checks whether a time slot is free and, if it is, proposes an event. Nothing is written to the calendar until a human approves, edits or rejects the proposal in the terminal.

### How it works

1. `main.py` sends a scheduling request to the agent (GPT-4o).
2. The agent calls `check_availability` to look for existing events in the slot.
3. If there is a conflict, the agent reports it and the run ends without asking for a decision.
4. If the slot is free, the agent calls `create_calendar_event`. The human-in-the-loop middleware pauses the run before the tool executes.
5. You choose what happens next:

| Decision | Result |
| --- | --- |
| `approve` | The event is created as proposed |
| `edit` | You type a new title, and the event is created with the original times and description |
| `reject` | No event is created, and the agent is told that the user canceled the action |

Any other answer is treated as a typo and the question is asked again.

### Tools used

There are two tools available to the agent:
- **check_availability** lists the events in the primary calendar between two ISO 8601 timestamps
- **create_calendar_event** adds an event to the primary calendar, with times in UTC (requires human approval)

### Safeguards

- **HumanInTheLoopMiddleware** interrupts every `create_calendar_event` call
- **ModelCallLimitMiddleware** stops the agent with an error after 5 model calls in a run, or 20 in a thread

### Setup

You need Python 3.12 or newer, [uv](https://docs.astral.sh/uv/), an OpenAI API key and a Google account.

1. Install the dependencies from this directory:
   ```bash
   uv sync
   ```
2. Copy `.env.example` to `.env` and set `OPENAI_API_KEY`.
3. In the Google Cloud Console, enable the Google Calendar API and create an OAuth client ID for a desktop app. Save the downloaded file in this directory as `credentials.json`.

The first calendar call opens a browser window for you to sign in. The resulting token is saved to `token.pickle` and reused in later runs. The `.env`, `credentials.json` and `token.pickle` files hold secrets and are ignored by git.

### Running

```bash
uv run main.py
```

The request is hardcoded as `user_input` in `run_scheduler_interaction()` in `main.py`. Change it there to schedule something else.

### Screenshots

Approving a proposed event, and the event in the calendar:

![Approving an event](screenshots/creating.PNG)
![The approved event in Google Calendar](screenshots/creatingcal.PNG)

Changing the title before the event is created (the event on the 10th):

![Editing an event title](screenshots/editing.PNG)
![The edited event in Google Calendar](screenshots/editingcal.PNG)

Rejecting a proposed event:

![Rejecting an event](screenshots/rejecting.PNG)

Requesting a slot that is already taken (second run):

![The agent reporting a conflict](screenshots/creatingslottaken.PNG)

### Modules written

- **main.py** contains the terminal interaction: it sends the request, asks for a decision and resumes the agent
- **agent.py** contains the agent definition, including the model, system prompt, middleware and checkpointer
- **tools.py** contains the Google sign-in and the two calendar tools
- **tests/** contains tests that run without API keys or network access

### Tests

From the root of the repository:

```bash
uv run --no-project --with pytest python -m pytest GoogleCalendar_scheduler/tests
```

### Limitations

- Each run handles one hardcoded request and one proposed event; it is not a continuous chat.
- Only the title can be changed with `edit`.
- The agent's state is kept in memory, so a paused run is lost when the program exits.
- Only the primary calendar is supported.
