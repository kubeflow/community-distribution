#!/usr/bin/env python3

from kfp import dsl
from kfp import kubernetes
import kfp
import logging
import os
import signal
import sys

logger = logging.getLogger("run_and_wait_for_pipeline")
logging.basicConfig(
    stream=sys.stdout,
    level=logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)


pipeline_client = kfp.Client()
experiment_name = "my-experiment"
experiment_namespace = os.environ.get("KF_PROFILE", "kubeflow-user-example-com")
RUN_TIMEOUT_SECONDS = 5 * 60


@dsl.component
def add_numbers(first_number: float, second_number: float) -> float:
    """Add two numbers."""
    return first_number + second_number


@dsl.pipeline(
    name="Addition pipeline",
    description="An example pipeline that performs addition calculations.",
)
def addition_pipeline(
    first_number: float = 1.0,
    second_number: float = 7.0,
):
    first_addition = add_numbers(first_number=first_number, second_number=4.0)
    second_addition = add_numbers(
        first_number=first_addition.output, second_number=second_number
    )
    for addition_task in (first_addition, second_addition):
        kubernetes.set_security_context(
            addition_task, run_as_user=1000, run_as_group=0, run_as_non_root=True
        )


def fail_on_timeout(signal_number, stack_frame):
    raise SystemExit(
        f"Pipeline Run did not finish within {RUN_TIMEOUT_SECONDS} seconds."
    )


try:
    logger.info(
        f"Trying to get experiment from {experiment_name=} {experiment_namespace=}."
    )
    experiment = pipeline_client.get_experiment(
        experiment_name=experiment_name, namespace=experiment_namespace
    )
    logger.info("Experiment found!")
except Exception:
    logger.info("Experiment not found, trying to create experiment.")
    experiment = pipeline_client.create_experiment(
        name=experiment_name, namespace=experiment_namespace
    )
    logger.info("Experiment created!")

try:
    logger.info("Trying to create Pipeline Run.")
    pipeline_run = pipeline_client.create_run_from_pipeline_func(
        addition_pipeline,
        arguments={"first_number": 7.0, "second_number": 8.0},
        experiment_id=experiment.experiment_id,
        enable_caching=False,
    )
except Exception as exception:
    logger.error(
        f"Failed to create Pipeline Run. Exception: {exception.__class__.__name__}: {str(exception)}"
    )
    raise SystemExit(1)

signal.signal(signal.SIGALRM, fail_on_timeout)
signal.alarm(RUN_TIMEOUT_SECONDS)
try:
    completed_pipeline_run = pipeline_client.wait_for_run_completion(
        run_id=pipeline_run.run_id, timeout=RUN_TIMEOUT_SECONDS, sleep_duration=10
    )
finally:
    signal.alarm(0)

if completed_pipeline_run.state != "SUCCEEDED":
    logger.error(
        "Pipeline Run failed in state %s: %s",
        completed_pipeline_run.state,
        completed_pipeline_run.error,
    )
    raise SystemExit(1)

logger.info("Finished Pipeline Run successfully.")
