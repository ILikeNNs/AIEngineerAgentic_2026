#!/usr/bin/env python
import sys
import warnings
from vibe_app.crew import VibeCodingTeam
from .tools.sandbox_tools import reset_sandbox

warnings.filterwarnings("ignore", category=SyntaxWarning, module="pysbd")

# This main file is intended to be a way for you to run your
# crew locally, so refrain from adding unnecessary logic into this file.
# Replace with inputs you want to test with, it will automatically
# interpolate any tasks and agents information

requirements = """
A web application that stores the user's reviews.
The app should allow the user to choose one of the four following categories from a dropdown list:
1. Movies
2. TV series
3. Computer games
4. Music albums
The app should allow the user to give a name to the review.
The app should allow the user to input the review text.
The app should allow the user to rate the reviewed item on a scale of 1 to 5, with increments of 0.1
The app should allow the user to record the review name, the review text and the item rating.
The app should allow the user to view all the past saved reviews.
The app should allow the user to sort all the past saved reviews in both ascending and descending order.
The app should allow the user to get an average rating for each of the four categories separately.
"""


def build_inputs(payload=None) -> dict:
    """
    Build the kickoff inputs. tasks.yaml interpolates {requirements}, so it must
    always be present. A trigger payload may override it with its own requirements.
    """
    inputs = {'requirements': requirements}
    if payload is not None:
        inputs['crewai_trigger_payload'] = payload
        if isinstance(payload, dict) and payload.get('requirements'):
            inputs['requirements'] = payload['requirements']
    return inputs


def run():
    """
    Run the crew.
    """
    inputs = build_inputs()

    try:
        reset_sandbox()
        VibeCodingTeam().crew().kickoff(inputs=inputs)
    except Exception as e:
        raise Exception(f"An error occurred while running the crew: {e}") from e


def train():
    """
    Train the crew for a given number of iterations.
    """
    inputs = build_inputs()
    try:
        VibeCodingTeam().crew().train(n_iterations=int(sys.argv[1]), filename=sys.argv[2], inputs=inputs)

    except Exception as e:
        raise Exception(f"An error occurred while training the crew: {e}") from e

def replay():
    """
    Replay the crew execution from a specific task.
    """
    try:
        VibeCodingTeam().crew().replay(task_id=sys.argv[1])

    except Exception as e:
        raise Exception(f"An error occurred while replaying the crew: {e}") from e

def test():
    """
    Test the crew execution and returns the results.
    """
    inputs = build_inputs()

    try:
        VibeCodingTeam().crew().test(n_iterations=int(sys.argv[1]), eval_llm=sys.argv[2], inputs=inputs)

    except Exception as e:
        raise Exception(f"An error occurred while testing the crew: {e}") from e

def run_with_trigger():
    """
    Run the crew with trigger payload.
    """
    import json

    if len(sys.argv) < 2:
        raise Exception("No trigger payload provided. Please provide JSON payload as argument.")

    try:
        trigger_payload = json.loads(sys.argv[1])
    except json.JSONDecodeError as e:
        raise Exception("Invalid JSON payload provided as argument") from e

    inputs = build_inputs(trigger_payload)

    try:
        result = VibeCodingTeam().crew().kickoff(inputs=inputs)
        return result
    except Exception as e:
        raise Exception(f"An error occurred while running the crew with trigger: {e}") from e
