"""
QA Localization & UI Bug Reporter Helper Tool
Automates annotation, image uploading, and Google Sheets logging.
"""

import sys
import base64
import requests
import subprocess
from PIL import Image, ImageDraw

FREEIMAGE_API_KEY = "6d207e02198a847aa98d0a2a901485a5"

def annotate_screenshot(input_path: str, output_path: str, rects: list, border_color="#FF0000", border_width=4, padding=6):
    """
    Draws red rectangle pointer boxes around specified coordinate dictionaries {'x', 'y', 'w', 'h'}.
    """
    img = Image.open(input_path)
    draw = ImageDraw.Draw(img)
    
    for r in rects:
        if not r:
            continue
        x, y, w, h = r['x'], r['y'], r['w'], r['h']
        x1 = max(0, x - padding)
        y1 = max(0, y - padding)
        x2 = x + w + padding
        y2 = y + h + padding
        for o in range(border_width):
            draw.rectangle([x1 - o, y1 - o, x2 + o, y2 + o], outline=border_color)
            
    img.save(output_path)
    print(f"[OK] Annotated screenshot saved to: {output_path}")
    return output_path

def upload_screenshot(image_path: str, api_key=FREEIMAGE_API_KEY) -> str:
    """
    Uploads screenshot to freeimage.host API and returns the public viewer URL.
    """
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
        
    url = "https://freeimage.host/api/1/upload"
    data = {
        "key": api_key,
        "action": "upload",
        "source": b64,
        "format": "json"
    }
    resp = requests.post(url, data=data, timeout=30)
    if resp.status_code == 200:
        viewer_url = resp.json().get("image", {}).get("url_viewer", "")
        print(f"[OK] Uploaded successfully: {viewer_url}")
        return viewer_url
    else:
        raise RuntimeError(f"Upload failed with status {resp.status_code}: {resp.text}")

def write_to_google_sheet(spreadsheet_id: str, cell_range: str, row_values: list):
    """
    Writes a consolidated row to Google Sheet using gsheets CLI mutate write with proper escaping.
    """
    escaped_cells = [
        str(cell).replace("\\", "\\\\").replace(",", "\\,").replace("|", "\\|")
        for cell in row_values
    ]
    values_arg = ",".join(escaped_cells)
    
    cmd = [
        "cmd.exe", "/c",
        "gsheets", "mutate", "write",
        spreadsheet_id,
        cell_range,
        values_arg
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if res.returncode == 0:
        print(f"[OK] Wrote to {cell_range}: {res.stdout.strip()}")
    else:
        print(f"[ERROR] Failed to write: {res.stderr.strip()}", file=sys.stderr)

if __name__ == "__main__":
    print("QA Localization & UI Bug Reporter Tool Loaded.")
