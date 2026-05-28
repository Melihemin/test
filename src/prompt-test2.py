import json
from pathlib import Path


def load_task(task_path):
	with open(task_path, "r", encoding="utf-8") as task_file:
		return json.load(task_file)


def build_instruction_block(task, format_name):
	expected_keys = ", ".join(task["expected_keys"])
	return f"""You are given a JSON input and must convert it into structured data.
Task name: {task['name']}
Task description: {task['content']}
Required keys: {expected_keys}
Target format: {format_name}

Rules:
- Return only valid {format_name} output.
- Preserve nested structure and key relationships.
- Include every required key.
- Do not add extra commentary or markdown fences.
"""


def generate_yaml_prompt(task):
	return f"""{build_instruction_block(task, 'YAML')}

Few-shot examples:
Input: Convert a product with id, brand, model, and price.
Output:
product:
	id: P123
	info:
		brand: Apple
		model: Mac Mini M4
	price: 599

Input: Convert a company with name and a nested address containing city and country.
Output:
company:
	name: Acme Corp
	address:
		city: Berlin
		country: Germany

Input: {task['content']}
Output:
"""


def generate_xml_prompt(task):
	return f"""{build_instruction_block(task, 'XML')}

Few-shot examples:
Input: Convert a product with id, brand, model, and price.
Output:
<product>
	<id>P123</id>
	<info>
		<brand>Apple</brand>
		<model>Mac Mini M4</model>
	</info>
	<price>599</price>
</product>

Input: Convert a company with name and a nested address containing city and country.
Output:
<company>
	<name>Acme Corp</name>
	<address>
		<city>Berlin</city>
		<country>Germany</country>
	</address>
</company>

Input: {task['content']}
Output:
"""


def generate_toml_prompt(task):
	return f"""{build_instruction_block(task, 'TOML')}

Few-shot examples:
Input: Convert a product with id, brand, model, and price.
Output:
[product]
id = "P123"
price = 599

[product.info]
brand = "Apple"
model = "Mac Mini M4"

Input: Convert a company with name and a nested address containing city and country.
Output:
[company]
name = "Acme Corp"

[company.address]
city = "Berlin"
country = "Germany"

Input: {task['content']}
Output:
"""


def generate_tonl_prompt(task):
	return f"""{build_instruction_block(task, 'TONL')}

Few-shot examples:
Input: Convert a product with id, brand, model, and price.
Output:
#version 1.0
product{{id,info,price}}:
	id: P123
	info{{brand,model}}:
		brand: Apple
		model: Mac Mini M4
	price: 599

Input: Convert a company with name and a nested address containing city and country.
Output:
#version 1.0
company{{name,address}}:
	name: Acme Corp
	address{{city,country}}:
		city: Berlin
		country: Germany

Input: {task['content']}
Output:
"""


if __name__ == "__main__":
	task_path = Path(__file__).resolve().parents[1] / "tasks" / "task-2.json"
	task = load_task(task_path)

	prompts = {
		"yaml": generate_yaml_prompt(task),
		"xml": generate_xml_prompt(task),
		"toml": generate_toml_prompt(task),
		"tonl": generate_tonl_prompt(task),
	}

	for format_name, prompt_text in prompts.items():
		print(f"\n===== {format_name.upper()} PROMPT =====\n")
		print(prompt_text)