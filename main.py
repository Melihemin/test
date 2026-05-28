import json
from json import JSONDecodeError
from urllib import error, request
from pathlib import Path
from datetime import datetime
from typing import Any, Optional

from src.logger import (
	append_csv_row,
	build_run_csv_path,
	build_task_record,
	capture_powermetrics_snapshot,
	ensure_results_dir,
)


BASE_URL = "http://localhost:11434"
SUPPORTED_FORMATS = ["yaml", "xml", "toml", "tonl"]


def load_tasks(tasks_dir: Path):
	tasks = []
	for task_path in sorted(tasks_dir.glob("task-*.json")):
		with open(task_path, "r", encoding="utf-8") as task_file:
			tasks.append(json.load(task_file))
	return tasks


def http_json(url: str, method: str = "GET", payload: Optional[dict[str, Any]] = None, timeout: int = 300) -> dict:
	data = None
	headers = {"Content-Type": "application/json"}
	if payload is not None:
		data = json.dumps(payload).encode("utf-8")
	req = request.Request(url, data=data, headers=headers, method=method)
	with request.urlopen(req, timeout=timeout) as response:
		return json.loads(response.read().decode("utf-8"))


def stream_ollama_request(model_name: str, prompt_text: str) -> dict[str, Any]:
	payload = {
		"model": model_name,
		"prompt": prompt_text,
		"stream": True,
		"options": {
			"temperature": 0.0,
			"num_predict": 4096,
		},
	}
	req = request.Request(
		f"{BASE_URL}/api/generate",
		data=json.dumps(payload).encode("utf-8"),
		headers={"Content-Type": "application/json"},
		method="POST",
	)
	with request.urlopen(req, timeout=300) as response:
		buffer = []
		thinking_buffer = []
		while True:
			chunk = response.readline()
			if not chunk:
				break
			line = chunk.decode("utf-8").strip()
			if not line:
				continue
			try:
				data = json.loads(line)
			except JSONDecodeError:
				continue
			thinking_piece = data.get("thinking", "")
			if thinking_piece:
				thinking_buffer.append(thinking_piece)
			piece = data.get("response", "")
			if piece:
				print(piece, end="", flush=True)
				buffer.append(piece)
			if data.get("done"):
				print()
				break

	return {"thinking": "".join(thinking_buffer), "response": "".join(buffer), "stream_active": True}


def fetch_available_models(base_url: str):
	try:
		data = http_json(f"{base_url}/api/tags")
		return [model["name"] for model in data.get("models", []) if model.get("name")]
	except Exception:
		return []


def prompt_choice(message: str, valid_choices: Optional[list[str]] = None, allow_blank: bool = False):
	while True:
		choice = input(message).strip()
		if allow_blank and choice == "":
			return choice
		if not valid_choices or choice in valid_choices:
			return choice
		print("Geçersiz seçim. Lütfen tekrar deneyin.")


def select_model() -> str:
	models = fetch_available_models(BASE_URL)
	print("\nMevcut Ollama modelleri:")
	if models:
		for index, model_name in enumerate(models, start=1):
			print(f"  {index}. {model_name}")
	else:
		print("  Model listesi alınamadı. Model adını elle girmeniz gerekecek.")

	model_input = prompt_choice(
		"\nModel adı ya da numarası girin (boş bırakıp ilk modeli seçebilirsiniz): ",
		allow_blank=True,
	)
	if model_input:
		if model_input.isdigit() and models:
			model_index = int(model_input) - 1
			if 0 <= model_index < len(models):
				return models[model_index]
		return model_input
	if models:
		return models[0]
	raise RuntimeError("Seçilecek model bulunamadı. Ollama serve çalışıyor mu?")


def select_tasks(tasks):
	print("\nMevcut testler:")
	for index, task in enumerate(tasks, start=1):
		print(
			f"  {index}. [{task['type']}] {task['name']} "
			f"(complexity: {task.get('complexity', '-')})"
		)

	selection = prompt_choice(
		"\nTest seçin (örn. 1,3 veya all): ",
		allow_blank=False,
	)
	if selection.lower() == "all":
		return tasks

	selected_tasks = []
	for part in selection.split(","):
		part = part.strip()
		if not part.isdigit():
			raise ValueError(f"Geçersiz test seçimi: {part}")
		index = int(part) - 1
		if index < 0 or index >= len(tasks):
			raise IndexError(f"Test numarası aralık dışında: {part}")
		selected_tasks.append(tasks[index])

	return selected_tasks


def select_format() -> str:
	print("\nÇıktı formatları:")
	for index, format_name in enumerate(SUPPORTED_FORMATS, start=1):
		print(f"  {index}. {format_name.upper()}")
	selection = prompt_choice("\nFormat seçin: ", valid_choices=[str(i) for i in range(1, len(SUPPORTED_FORMATS) + 1)])
	return SUPPORTED_FORMATS[int(selection) - 1]


def build_prompt(task, output_format: str) -> str:
	input_kind = "JSON input" if task.get("type") == "conversion" else "natural language request"
	expected_keys = ", ".join(task.get("expected_keys", []))
	return f"""You are given a {input_kind} and must convert it into structured data.
Task name: {task['name']}
Task description: {task['content']}
Required keys: {expected_keys}
Target format: {output_format.upper()}

Rules:
- Return only valid {output_format.upper()} output.
- Preserve the meaning of the input.
- Include every required key.
- Do not add extra commentary or markdown fences.

Input:
{task['content']}

Output:
"""


def run_ollama_request(model_name: str, prompt_text: str) -> dict[str, Any]:
	use_streaming = prompt_choice("Streaming modunu kullan? (y/n): ", valid_choices=["y", "n"])
	if use_streaming == "y":
		result = stream_ollama_request(model_name, prompt_text)
		result["stream_active"] = True
		return result

	payload = {
		"model": model_name,
		"prompt": prompt_text,
		"stream": False,
		"options": {
			"temperature": 0.0,
			"num_predict": 4096,
		},
	}
	data = http_json(f"{BASE_URL}/api/generate", method="POST", payload=payload, timeout=300)
	return {"thinking": data.get("thinking", ""), "response": data.get("response", ""), "stream_active": False}


def main():
	root_dir = Path(__file__).resolve().parent
	tasks = load_tasks(root_dir / "tasks")
	run_started_at = datetime.now()
	results_dir = ensure_results_dir(root_dir)
	run_csv_path = build_run_csv_path(results_dir, run_started_at)

	print("ComparisionBenchmark terminal arayüzü")
	print("Model adı, test ve format seçerek Ollama çıktısı alabilirsiniz.")

	model_name = select_model()
	selected_tasks = select_tasks(tasks)
	output_format = select_format()

	print(f"\nSeçilen model: {model_name}")
	print(f"Seçilen format: {output_format.upper()}")
	print(f"Seçilen test sayısı: {len(selected_tasks)}")

	for task in selected_tasks:
		print(f"\n===== {task['name']} =====")
		prompt_text = build_prompt(task, output_format)
		task_started_at = datetime.now()
		power_start = capture_powermetrics_snapshot()
		status = "success"
		error_message = ""
		result: dict[str, Any] = {
			"thinking": "",
			"response": "",
			"stream_active": False,
		}
		try:
			print("[thinking]")
			result = run_ollama_request(model_name, prompt_text)
			if result.get("thinking") and not result.get("stream_active"):
				print(result["thinking"])
			if result.get("response") and not result.get("stream_active"):
				print("[response]")
				print(result["response"])
		except (error.URLError, TimeoutError, ValueError) as exc:
			status = "failed"
			error_message = str(exc)
			print(f"Ollama isteği başarısız oldu: {exc}")
			raise
		finally:
			power_end = capture_powermetrics_snapshot()
			task_finished_at = datetime.now()
			metrics_row = build_task_record(
				task=task,
				model_name=model_name,
				output_format=output_format,
				result=result,
				started_at=task_started_at,
				finished_at=task_finished_at,
				power_start=power_start,
				power_end=power_end,
				status=status,
				error_message=error_message,
			)
			append_csv_row(run_csv_path, metrics_row)
			print(f"[csv kaydedildi] {run_csv_path}")


if __name__ == "__main__":
	main()
