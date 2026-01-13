import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "enset_data.json")


def load_enset_context() -> str:
    """
    Reads ENSET data file and returns text context for Ollama
    """
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Convert JSON to readable text
        context_parts = []

        def parse_dict(d, prefix=""):
            for key, value in d.items():
                if isinstance(value, dict):
                    context_parts.append(f"{prefix}{key.upper()}:")
                    parse_dict(value, prefix + "  ")
                elif isinstance(value, list):
                    context_parts.append(f"{prefix}{key.upper()}:")
                    for item in value:
                        context_parts.append(f"{prefix}- {item}")
                else:
                    context_parts.append(f"{prefix}{key}: {value}")

        parse_dict(data)
        return "\n".join(context_parts)

    except Exception as e:
        print(f"⚠️ Failed to load ENSET context: {e}")
        return ""
