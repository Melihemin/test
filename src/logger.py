from __future__ import annotations

import csv
import re
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Optional


POWERMETRICS_COMMAND = [
    "sudo",
    "-n",
    "powermetrics",
    "-i",
    "1000",
    "-n",
    "1",
    "-s",
    "cpu_power,gpu_power,ane_power",
]

POWER_PATTERNS = {
    "cpu_power_mw": re.compile(r"(?i)\bcpu\s+power\s*[:=]\s*([0-9]+(?:\.[0-9]+)?)\s*(m?w)?"),
    "gpu_power_mw": re.compile(r"(?i)\bgpu\s+power\s*[:=]\s*([0-9]+(?:\.[0-9]+)?)\s*(m?w)?"),
    "ane_power_mw": re.compile(r"(?i)\bane\s+power\s*[:=]\s*([0-9]+(?:\.[0-9]+)?)\s*(m?w)?"),
}


def ensure_results_dir(root_dir: Path) -> Path:
	results_dir = root_dir / "results"
	results_dir.mkdir(parents=True, exist_ok=True)
	return results_dir


def build_run_csv_path(results_dir: Path, run_started_at: datetime) -> Path:
	return results_dir / f"energy_metrics_{run_started_at:%Y%m%d_%H%M%S_%f}.csv"


def _parse_power_value(text: str, pattern: re.Pattern[str]) -> Optional[float]:
	match = pattern.search(text)
	if not match:
		return None
	value = float(match.group(1))
	unit = (match.group(2) or "mW").lower()
	if unit == "w":
		return value * 1000.0
	return value


def capture_powermetrics_snapshot() -> dict[str, Any]:
	try:
		result = subprocess.run(
			POWERMETRICS_COMMAND,
			capture_output=True,
			text=True,
			timeout=30,
			check=False,
		)
	except FileNotFoundError as exc:
		return {
			"status": "unavailable",
			"error": f"powermetrics not found: {exc}",
			"cpu_power_mw": None,
			"gpu_power_mw": None,
			"ane_power_mw": None,
		}
	except subprocess.TimeoutExpired as exc:
		return {
			"status": "timeout",
			"error": f"powermetrics timed out: {exc}",
			"cpu_power_mw": None,
			"gpu_power_mw": None,
			"ane_power_mw": None,
		}

	raw_output = f"{result.stdout}\n{result.stderr}".strip()
	if result.returncode != 0:
		return {
			"status": "unavailable",
			"error": raw_output or f"powermetrics exited with code {result.returncode}",
			"cpu_power_mw": None,
			"gpu_power_mw": None,
			"ane_power_mw": None,
		}

	cpu_power_mw = _parse_power_value(raw_output, POWER_PATTERNS["cpu_power_mw"])
	gpu_power_mw = _parse_power_value(raw_output, POWER_PATTERNS["gpu_power_mw"])
	ane_power_mw = _parse_power_value(raw_output, POWER_PATTERNS["ane_power_mw"])
	status = "ok" if any(value is not None for value in (cpu_power_mw, gpu_power_mw, ane_power_mw)) else "unparsed"
	return {
		"status": status,
		"error": "" if status == "ok" else "powermetrics output could not be parsed",
		"cpu_power_mw": cpu_power_mw,
		"gpu_power_mw": gpu_power_mw,
		"ane_power_mw": ane_power_mw,
		"raw_output": raw_output[:4000],
	}


def _average(value1: Optional[float], value2: Optional[float]) -> Optional[float]:
	if value1 is None or value2 is None:
		return None
	return (value1 + value2) / 2.0


def _estimated_energy_mwh(average_power_mw: Optional[float], duration_seconds: float) -> Optional[float]:
	if average_power_mw is None:
		return None
	return round((average_power_mw * duration_seconds) / 3600.0, 6)


def build_task_record(
	task: dict[str, Any],
	model_name: str,
	output_format: str,
	result: dict[str, Any],
	started_at: datetime,
	finished_at: datetime,
	power_start: dict[str, Any],
	power_end: dict[str, Any],
	status: str,
	error_message: str = "",
) -> dict[str, Any]:
	duration_seconds = (finished_at - started_at).total_seconds()
	average_cpu_power_mw = _average(power_start.get("cpu_power_mw"), power_end.get("cpu_power_mw"))
	average_gpu_power_mw = _average(power_start.get("gpu_power_mw"), power_end.get("gpu_power_mw"))
	average_ane_power_mw = _average(power_start.get("ane_power_mw"), power_end.get("ane_power_mw"))
	known_average_powers = [
		value for value in (average_cpu_power_mw, average_gpu_power_mw, average_ane_power_mw) if value is not None
	]
	average_total_power_mw = sum(known_average_powers) if known_average_powers else None

	return {
		"run_date": started_at.strftime("%Y-%m-%d"),
		"run_time": started_at.strftime("%H:%M:%S"),
		"task_started_at": started_at.isoformat(timespec="seconds"),
		"task_finished_at": finished_at.isoformat(timespec="seconds"),
		"task_id": task.get("id", ""),
		"task_name": task.get("name", ""),
		"task_type": task.get("type", ""),
		"task_complexity": task.get("complexity", ""),
		"model_name": model_name,
		"output_format": output_format.upper(),
		"stream_active": result.get("stream_active", False),
		"status": status,
		"error_message": error_message,
		"prompt_eval_count": result.get("prompt_eval_count", ""),
		"prompt_eval_duration_ns": result.get("prompt_eval_duration", ""),
		"eval_count": result.get("eval_count", ""),
		"eval_duration_ns": result.get("eval_duration", ""),
		"total_duration_ns": result.get("total_duration", ""),
		"thinking_chars": len(result.get("thinking", "") or ""),
		"response_chars": len(result.get("response", "") or ""),
		"powermetrics_start_status": power_start.get("status", ""),
		"powermetrics_end_status": power_end.get("status", ""),
		"powermetrics_start_error": power_start.get("error", ""),
		"powermetrics_end_error": power_end.get("error", ""),
		"cpu_power_start_mw": power_start.get("cpu_power_mw", ""),
		"cpu_power_end_mw": power_end.get("cpu_power_mw", ""),
		"gpu_power_start_mw": power_start.get("gpu_power_mw", ""),
		"gpu_power_end_mw": power_end.get("gpu_power_mw", ""),
		"ane_power_start_mw": power_start.get("ane_power_mw", ""),
		"ane_power_end_mw": power_end.get("ane_power_mw", ""),
		"avg_cpu_power_mw": average_cpu_power_mw if average_cpu_power_mw is not None else "",
		"avg_gpu_power_mw": average_gpu_power_mw if average_gpu_power_mw is not None else "",
		"avg_ane_power_mw": average_ane_power_mw if average_ane_power_mw is not None else "",
		"estimated_total_energy_mwh": _estimated_energy_mwh(average_total_power_mw, duration_seconds),
	}


def append_csv_row(csv_path: Path, row: dict[str, Any]) -> None:
	file_exists = csv_path.exists()
	with open(csv_path, "a", newline="", encoding="utf-8") as csv_file:
		writer = csv.DictWriter(csv_file, fieldnames=list(row.keys()))
		if not file_exists:
			writer.writeheader()
		writer.writerow(row)
