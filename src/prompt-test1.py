import json
from pathlib import Path


def load_task(task_path):
		with open(task_path, "r", encoding="utf-8") as task_file:
				return json.load(task_file)


def build_instruction_block(task, format_name):
		expected_keys = ", ".join(task["expected_keys"])
		return f"""You are given a natural language request and must convert it into structured data.
Task name: {task['name']}
Task description: {task['content']}
Required keys: {expected_keys}
Target format: {format_name}

Rules:
- Return only valid {format_name} output.
- Preserve the meaning of the request.
- Include every required key.
- Do not add extra commentary or markdown fences.
"""


def generate_yaml_prompt(task):
		return f"""{build_instruction_block(task, 'YAML')}

Few-shot examples:
Input: Create a list of 2 books with title, author, and year.
Output:
books:
	- title: The Alchemist
		author: Paulo Coelho
		year: 1988
	- title: 1984
		author: George Orwell
		year: 1949

Input: Create a profile for one user with id, name, and role.
Output:
user:
	id: 1
	name: Alice
	role: admin

Input: Create a list of 3 tasks with id, title, and done.
Output:
tasks:
	- id: 1
	  title: Write report
	  done: false
	- id: 2
	  title: Review code
	  done: true
	- id: 3
	  title: Update docs
	  done: false

Input: {task['content']}
Output:
"""


def generate_xml_prompt(task):
		return f"""{build_instruction_block(task, 'XML')}

Few-shot examples:
Input: Create a list of 2 books with title, author, and year.
Output:
<books>
	<book>
		<title>The Alchemist</title>
		<author>Paulo Coelho</author>
		<year>1988</year>
	</book>
	<book>
		<title>1984</title>
		<author>George Orwell</author>
		<year>1949</year>
	</book>
</books>

Input: Create a profile for one user with id, name, and role.
Output:
<user>
	<id>1</id>
	<name>Alice</name>
	<role>admin</role>
</user>

Input: Create a list of 3 tasks with id, title, and done.
Output:
<tasks>
	<task>
		<id>1</id>
		<title>Write report</title>
		<done>false</done>
	</task>
	<task>
		<id>2</id>
		<title>Review code</title>
		<done>true</done>
	</task>
	<task>
		<id>3</id>
		<title>Update docs</title>
		<done>false</done>
	</task>
</tasks>

Input: {task['content']}
Output:
"""


def generate_toml_prompt(task):
		return f"""{build_instruction_block(task, 'TOML')}

Few-shot examples:
Input: Create a list of 2 books with title, author, and year.
Output:
books = [
  {{ title = "The Alchemist", author = "Paulo Coelho", year = 1988 }},
  {{ title = "1984", author = "George Orwell", year = 1949 }}
]

Input: Create a profile for one user with id, name, and role.
Output:
user = {{ id = 1, name = "Alice", role = "admin" }}

Input: Create a list of 3 tasks with id, title, and done.
Output:
tasks = [
	{{ id = 1, title = "Write report", done = false }},
	{{ id = 2, title = "Review code", done = true }},
	{{ id = 3, title = "Update docs", done = false }}
]

Input: {task['content']}
Output:
"""


def generate_tonl_prompt(task):
    return f"""{build_instruction_block(task, 'TONL')}

Few-shot examples:
Input: Create a list of 2 books with title, author, and year.
Output:
#version 1.0
books[2]{{title,author,year}}:
	The Alchemist, Paulo Coelho, 1988
	1984, George Orwell, 1949

Input: Create a profile for one user with id, name, and role.
Output:
#version 1.0
user{{id,name,role}}:
	1, Alice, admin

Input: Create a list of 3 tasks with id, title, and done.
Output:
#version 1.0
tasks[3]{{id,title,done}}:
	1, Write report, false
	2, Review code, true
	3, Update docs, false

Input: {task['content']}
Output:
"""


if __name__ == "__main__":
	task_path = Path(__file__).resolve().parents[1] / "tasks" / "task-1.json"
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