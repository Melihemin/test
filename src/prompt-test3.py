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
- Preserve nested structure, arrays, and field relationships.
- Include every required key.
- Do not add extra commentary or markdown fences.
"""


def generate_yaml_prompt(task):
	return f"""{build_instruction_block(task, 'YAML')}

Few-shot examples:
Input: Generate a weather summary for Paris with location metadata, current metrics, and a 3-day forecast.
Output:
report:
	location_metadata:
		city: Paris
		country: France
		coordinates:
			lat: 48.8566
			lon: 2.3522
	current_metrics:
		temperature_c: 18
		feels_like_c: 17
		humidity_percent: 55
		visibility_km: 10
	forecast:
		- day: Monday
		  temp_c: 19
		  condition: Clear
		- day: Tuesday
		  temp_c: 21
		  condition: Cloudy
		- day: Wednesday
		  temp_c: 17
		  condition: Rain

Input: Generate a traffic report with station metadata, current load metrics, and a 2-item incident list.
Output:
traffic_report:
	station_metadata:
		name: Central Station
		city: London
	current_metrics:
		delay_minutes: 8
		crowd_level: High
	incidents:
		- type: Signal fault
		  severity: Medium
		- type: Platform congestion
		  severity: Low

Input: {task['content']}
Output:
"""


def generate_xml_prompt(task):
	return f"""{build_instruction_block(task, 'XML')}

Few-shot examples:
Input: Generate a weather summary for Paris with location metadata, current metrics, and a 3-day forecast.
Output:
<report>
	<location_metadata>
		<city>Paris</city>
		<country>France</country>
		<coordinates>
			<lat>48.8566</lat>
			<lon>2.3522</lon>
		</coordinates>
	</location_metadata>
	<current_metrics>
		<temperature_c>18</temperature_c>
		<feels_like_c>17</feels_like_c>
		<humidity_percent>55</humidity_percent>
		<visibility_km>10</visibility_km>
	</current_metrics>
	<forecast>
		<day>
			<name>Monday</name>
			<temp_c>19</temp_c>
			<condition>Clear</condition>
		</day>
		<day>
			<name>Tuesday</name>
			<temp_c>21</temp_c>
			<condition>Cloudy</condition>
		</day>
		<day>
			<name>Wednesday</name>
			<temp_c>17</temp_c>
			<condition>Rain</condition>
		</day>
	</forecast>
</report>

Input: Generate a traffic report with station metadata, current load metrics, and a 2-item incident list.
Output:
<traffic_report>
	<station_metadata>
		<name>Central Station</name>
		<city>London</city>
	</station_metadata>
	<current_metrics>
		<delay_minutes>8</delay_minutes>
		<crowd_level>High</crowd_level>
	</current_metrics>
	<incidents>
		<incident>
			<type>Signal fault</type>
			<severity>Medium</severity>
		</incident>
		<incident>
			<type>Platform congestion</type>
			<severity>Low</severity>
		</incident>
	</incidents>
</traffic_report>

Input: {task['content']}
Output:
"""


def generate_toml_prompt(task):
	return f"""{build_instruction_block(task, 'TOML')}

Few-shot examples:
Input: Generate a weather summary for Paris with location metadata, current metrics, and a 3-day forecast.
Output:
[report.location_metadata]
city = "Paris"
country = "France"

[report.location_metadata.coordinates]
lat = 48.8566
lon = 2.3522

[report.current_metrics]
temperature_c = 18
feels_like_c = 17
humidity_percent = 55
visibility_km = 10

[[report.forecast]]
day = "Monday"
temp_c = 19
condition = "Clear"

[[report.forecast]]
day = "Tuesday"
temp_c = 21
condition = "Cloudy"

[[report.forecast]]
day = "Wednesday"
temp_c = 17
condition = "Rain"

Input: Generate a traffic report with station metadata, current load metrics, and a 2-item incident list.
Output:
[traffic_report.station_metadata]
name = "Central Station"
city = "London"

[traffic_report.current_metrics]
delay_minutes = 8
crowd_level = "High"

[[traffic_report.incidents]]
type = "Signal fault"
severity = "Medium"

[[traffic_report.incidents]]
type = "Platform congestion"
severity = "Low"

Input: {task['content']}
Output:
"""


def generate_tonl_prompt(task):
	return f"""{build_instruction_block(task, 'TONL')}

Few-shot examples:
Input: Generate a weather summary for Paris with location metadata, current metrics, and a 3-day forecast.
Output:
#version 1.0
report{{location_metadata,current_metrics,forecast}}:
	location_metadata{{city,country,coordinates}}:
		city: Paris
		country: France
		coordinates{{lat,lon}}:
			lat: 48.8566
			lon: 2.3522
	current_metrics{{temperature_c,feels_like_c,humidity_percent,visibility_km}}:
		temperature_c: 18
		feels_like_c: 17
		humidity_percent: 55
		visibility_km: 10
	forecast[3]{{day,temp_c,condition}}:
		day: Monday
		temp_c: 19
		condition: Clear
		day: Tuesday
		temp_c: 21
		condition: Cloudy
		day: Wednesday
		temp_c: 17
		condition: Rain

Input: Generate a traffic report with station metadata, current load metrics, and a 2-item incident list.
Output:
#version 1.0
traffic_report{{station_metadata,current_metrics,incidents}}:
	station_metadata{{name,city}}:
		name: Central Station
		city: London
	current_metrics{{delay_minutes,crowd_level}}:
		delay_minutes: 8
		crowd_level: High
	incidents[2]{{type,severity}}:
		type: Signal fault
		severity: Medium
		type: Platform congestion
		severity: Low

Input: {task['content']}
Output:
"""


if __name__ == "__main__":
	task_path = Path(__file__).resolve().parents[1] / "tasks" / "task-3.json"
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