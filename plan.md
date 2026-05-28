model seçimi ve ollama request

powermetrics

tasks planning

    This project benchmarks LLMs on their ability to generate and convert structured data in various formats (JSON, YAML, XML, TONL) and measures the energy efficiency of each format.

    Academic Methodology

    Task Types:
        generation: Natural language to structured format.
        conversion: JSON to target format.  



    [
  {
    "id": 1,
    "type": "generation",
    "complexity": "simple",
    "name": "User List",
    "content": "Create a list of 3 users with id, name, and role.",
    "expected_keys": ["id", "name", "role"]
  },
  {
    "id": 2,
    "type": "conversion",
    "complexity": "nested",
    "name": "Nested Product Conversion",
    "content": "{\"product\": {\"id\": \"P123\", \"info\": {\"brand\": \"Apple\", \"model\": \"Mac Mini M4\"}, \"price\": 599}}",
    "expected_keys": ["product", "id", "info", "brand", "model", "price"]
  },
  {
    "id": 3,
    "type": "generation",
    "complexity": "nested",
    "name": "Weather Report Extended",
    "content": "Current weather for London: temperature 15C, humidity 60%, condition 'Cloudy', and a 5-day forecast summary.",
    "expected_keys": ["temperature", "humidity", "condition", "forecast"]
  }
]

logging

