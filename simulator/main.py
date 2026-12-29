"""Command-line interface for the PRE-SHIELD Virtual Sensor Simulator."""

import argparse
import os
import sys
from simulator.adapters.client import (
    ConsoleTelemetryClient,
    HttpTelemetryClient,
    TelemetryConflictError,
    TelemetryConnectionError,
    TelemetryError,
    TelemetryHttpError,
    TelemetryTimeoutError,
    TelemetryValidationError,
)
from simulator.config import SimulatorConfig
from simulator.scenarios import SCENARIOS, get_scenario


def build_parser() -> argparse.ArgumentParser:
    """Construct CLI argument parser for simulation execution."""
    parser = argparse.ArgumentParser(
        prog="python -m simulator.main",
        description="PRE-SHIELD Virtual Sensor Simulator — Generates Canonical Observations.",
    )
    parser.add_argument(
        "--scenario",
        type=str,
        default="normal",
        choices=list(SCENARIOS.keys()),
        help=f"Scenario to simulate (choices: {', '.join(SCENARIOS.keys())}; default: normal).",
    )
    parser.add_argument(
        "--steps",
        type=int,
        default=5,
        help="Number of simulation clock ticks to execute (default: 5).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Pseudo-random seed for deterministic sensor generation (default: 42).",
    )
    parser.add_argument(
        "--site-id",
        type=str,
        default="SITE-001",
        help="Monitoring site identifier (default: SITE-001).",
    )
    parser.add_argument(
        "--time-step",
        type=int,
        default=60,
        help="Simulation clock step duration in seconds (default: 60).",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="console",
        choices=["console", "api"],
        help="Output destination: 'console' (prints JSON) or 'api' (transmits to backend) (default: console).",
    )
    parser.add_argument(
        "--api-url",
        type=str,
        default=None,
        help="Backend base URL for API transmission (default: PRE_SHIELD_API_URL or http://127.0.0.1:8000).",
    )
    return parser


def main() -> None:
    """Execute the simulation based on CLI arguments."""
    parser = build_parser()
    args = parser.parse_args()

    api_base_url = args.api_url or os.getenv("PRE_SHIELD_API_URL", "http://127.0.0.1:8000")

    config = SimulatorConfig(
        site_id=args.site_id,
        seed=args.seed,
        time_step_seconds=args.time_step,
        api_base_url=api_base_url,
    )

    try:
        scenario = get_scenario(
            args.scenario,
            config=config,
            seed=args.seed,
            time_step_seconds=args.time_step,
        )
    except ValueError as exc:
        sys.stderr.write(f"{exc}\n")
        sys.exit(1)

    if args.output == "console":
        observations = scenario.run(steps=args.steps)
        client = ConsoleTelemetryClient()
        client.send_batch(observations)
        return

    if args.output == "api":
        http_client = HttpTelemetryClient(
            base_url=config.api_base_url,
            timeout=config.api_timeout,
        )
        total_generated = 0
        total_accepted = 0

        for step_idx in range(1, args.steps + 1):
            batch = scenario.step()
            total_generated += len(batch)

            try:
                result = http_client.send_batch(batch)
                accepted_count = result.get("count", len(batch))
                total_accepted += accepted_count
            except TelemetryConflictError as exc:
                sys.stderr.write(
                    f"Error during step {step_idx}: Duplicate observation / batch rejected (HTTP 409): {exc}\n"
                )
                sys.exit(1)
            except TelemetryValidationError as exc:
                sys.stderr.write(
                    f"Error during step {step_idx}: Observation validation error (HTTP 422): {exc}\n"
                )
                sys.exit(1)
            except TelemetryConnectionError as exc:
                sys.stderr.write(
                    f"Error during step {step_idx}: Backend unavailable / connection refused: {exc}\n"
                )
                sys.exit(1)
            except TelemetryTimeoutError as exc:
                sys.stderr.write(f"Error during step {step_idx}: Request timed out: {exc}\n")
                sys.exit(1)
            except TelemetryHttpError as exc:
                sys.stderr.write(f"Error during step {step_idx}: HTTP {exc.status_code} failure: {exc}\n")
                sys.exit(1)
            except TelemetryError as exc:
                sys.stderr.write(f"Error during step {step_idx}: Telemetry transport error: {exc}\n")
                sys.exit(1)
            except Exception as exc:
                sys.stderr.write(f"Unexpected error during step {step_idx}: {exc}\n")
                sys.exit(1)

        print(f"Total observations generated: {total_generated}")
        print(f"Total observations accepted: {total_accepted}")


if __name__ == "__main__":
    main()
