import requests
import json

url = "http://localhost:5000/normalize"
data = {
    "values": [
        "TamilNadu", "tamilnadu", "TN", "TamiLNadu", 
        "Kerala", "kerala", "KERALA", 
        "New York", "new york", "NY"
    ],
    "output": "html"  # This will generate an HTML file
}

response = requests.post(url, json=data)
print(json.dumps(response.json(), indent=2))