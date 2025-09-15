from flask import Flask, request, jsonify, render_template_string
import re
from collections import defaultdict
import json
from datetime import datetime

app = Flask(__name__)

class TextNormalizer:
    def __init__(self):
        self.normalization_map = {}  # normalized -> canonical form
        self.value_to_group = {}     # original value -> group ID
        self.groups = defaultdict(list)  # group ID -> list of values
        self.next_group_id = 1
    
    def normalize_text(self, text):
        """Normalize text by converting to lowercase and removing special characters"""
        if not isinstance(text, str):
            return ""
        # Convert to lowercase, remove spaces and special characters
        return re.sub(r'[^a-z0-9]', '', text.lower())
    
    def process_values(self, values):
        """Process a list of values and group similar ones"""
        if not values:
            return
        
        # First pass: normalize and find potential groups
        normalized_values = {}
        for value in values:
            norm = self.normalize_text(value)
            if norm:
                if norm not in normalized_values:
                    normalized_values[norm] = []
                normalized_values[norm].append(value)
        
        # Second pass: assign group IDs
        results = []
        for norm, originals in normalized_values.items():
            if norm in self.normalization_map:
                # We've seen this normalized form before
                canonical = self.normalization_map[norm]
                group_id = self.value_to_group[canonical]
            else:
                # New normalized form - create a new group
                canonical = originals[0]  # Use first occurrence as canonical form
                self.normalization_map[norm] = canonical
                group_id = self.next_group_id
                self.value_to_group[canonical] = group_id
                self.next_group_id += 1
            
            # Add all original values to this group
            for original in originals:
                self.value_to_group[original] = group_id
                self.groups[group_id].append(original)
                results.append({
                    "value": original,
                    "group_id": group_id,
                    "canonical_form": canonical
                })
        
        return results

# Global normalizer instance
normalizer = TextNormalizer()

# HTML template for the output
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Text Normalization Results</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }
        table { border-collapse: collapse; width: 100%; margin: 20px 0; }
        th, td { border: 1px solid #ddd; padding: 12px; text-align: left; }
        th { background-color: #f2f2f2; }
        tr:nth-child(even) { background-color: #f9f9f9; }
        .group-header { background-color: #e8f4f8; font-weight: bold; }
        .summary { background-color: #f0f8f0; padding: 15px; border-radius: 5px; }
    </style>
</head>
<body>
    <h1>Text Normalization Results</h1>
    <div class="summary">
        <p><strong>Processed:</strong> {{ total_values }} values</p>
        <p><strong>Groups:</strong> {{ total_groups }} unique groups</p>
        <p><strong>Generated:</strong> {{ timestamp }}</p>
    </div>
    
    <h2>Group Summary</h2>
    <table>
        <tr>
            <th>Group ID</th>
            <th>Canonical Form</th>
            <th>Values in Group</th>
            <th>Count</th>
        </tr>
        {% for group_id, group_data in group_summary.items() %}
        <tr class="group-header">
            <td>{{ group_id }}</td>
            <td>{{ group_data.canonical_form }}</td>
            <td colspan="2">{{ group_data.values | join(', ') }}</td>
        </tr>
        {% endfor %}
    </table>
    
    <h2>Detailed Results</h2>
    <table>
        <tr>
            <th>Original Value</th>
            <th>Group ID</th>
            <th>Canonical Form</th>
        </tr>
        {% for result in results %}
        <tr>
            <td>{{ result.value }}</td>
            <td>{{ result.group_id }}</td>
            <td>{{ result.canonical_form }}</td>
        </tr>
        {% endfor %}
    </table>
</body>
</html>
"""

@app.route('/normalize', methods=['POST'])
def normalize():
    """
    Normalize a list of values and group similar ones
    Expects JSON: {"values": ["value1", "value2", ...], "output": "html"|"json"}
    """
    try:
        data = request.get_json()
        if not data or 'values' not in data:
            return jsonify({"error": "Missing 'values' field"}), 400
        
        values = data['values']
        output_format = data.get('output', 'json')
        
        if not isinstance(values, list):
            return jsonify({"error": "'values' must be a list"}), 400
        
        # Process the values
        results = normalizer.process_values(values)
        
        # Create group summary
        group_summary = {}
        for result in results:
            group_id = result['group_id']
            if group_id not in group_summary:
                group_summary[group_id] = {
                    "canonical_form": result['canonical_form'],
                    "values": []
                }
            group_summary[group_id]["values"].append(result['value'])
        
        # Return in requested format
        if output_format.lower() == 'html':
            html_output = render_template_string(
                HTML_TEMPLATE,
                results=results,
                group_summary=group_summary,
                total_groups=len(group_summary),
                total_values=len(values),
                timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
            
            # Save to file
            filename = f"normalization_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(html_output)
            
            return jsonify({
                "message": f"HTML report saved as {filename}",
                "filename": filename,
                "total_values": len(values),
                "total_groups": len(group_summary)
            })
        else:
            return jsonify({
                "results": results,
                "group_summary": group_summary,
                "total_groups": len(group_summary),
                "message": f"Processed {len(values)} values into {len(group_summary)} groups"
            })
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/groups', methods=['GET'])
def get_groups():
    """Get all groups and their values"""
    return jsonify({
        "groups": normalizer.groups,
        "total_groups": len(normalizer.groups)
    })

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy", 
        "total_groups": len(normalizer.groups),
        "total_values": len(normalizer.value_to_group)
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)