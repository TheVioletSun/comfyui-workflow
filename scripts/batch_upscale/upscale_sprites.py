import json
import os
import requests
import shutil
import time
import urllib.request
import uuid
import websocket  # pip install websocket-client

SERVER_ADDRESS = "127.0.0.1:8188"
CLIENT_ID = str(uuid.uuid4())

SOURCE_IMAGES_DIR = "/path/to/source/images"    # Change to your path
OUTPUT_IMAGES_DIR = "/path/to/output/images"    # Change to your path
WORKFLOW_FILE = "upscale-sprites-api.json"      # Make sure Dev options are enabled for ComfyUI and the file is next to the python script

LOAD_IMAGE_NODE_ID = "2"
SAVE_IMAGE_NODE_ID = "4"

def upload_image(filepath, server_address=SERVER_ADDRESS):
    filename = os.path.basename(filepath)
    with open(filepath, "rb") as f:
        files = {"image": (filename, f, "image/png")}
        data = {"overwrite": "true"}
        resp = requests.post(
            f"http://{server_address}/upload/image",
            files=files,
            data=data,
        )
        resp.raise_for_status()
        # Returns dict like: {"name": "sprite_01.png", "subfolder": "", "type": "input"}
        return resp.json()["name"]

def save_outputs_to_custom_dir(
    prompt_id, filepath, server_address=SERVER_ADDRESS
):
    # 1. Fetch execution history for this prompt
    hist_resp = requests.get(f"http://{server_address}/history/{prompt_id}")
    hist_resp.raise_for_status()
    history = hist_resp.json()[prompt_id]

    # 2. Grab image metadata from your SaveImage node
    images = history["outputs"][SAVE_IMAGE_NODE_ID]["images"]
    for img_info in images:
        params = {
            "filename": img_info["filename"],
            "subfolder": img_info["subfolder"],
            "type": img_info["type"],
        }
        # 3. Download image bytes from ComfyUI and write to your custom path
        img_resp = requests.get(f"http://{server_address}/view", params=params)
        img_resp.raise_for_status()

        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, "wb") as f:
            f.write(img_resp.content)

def queue_prompt(prompt_workflow):
    payload = {"prompt": prompt_workflow, "client_id": CLIENT_ID}
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(f"http://{SERVER_ADDRESS}/prompt", data=data)
    with urllib.request.urlopen(req) as response:
        return json.loads(response.read())


def wait_for_completion(ws, prompt_id):
    while True:
        out = ws.recv()
        if isinstance(out, str):
            message = json.loads(out)
            if message["type"] == "executing":
                data = message["data"]
                # When node is None and prompt_id matches, execution is complete
                if data["node"] is None and data["prompt_id"] == prompt_id:
                    break


def main():
    with open(WORKFLOW_FILE, "r", encoding="utf-8") as f:
        base_workflow = json.load(f)

    ws = websocket.WebSocket()
    ws.connect(f"ws://{SERVER_ADDRESS}/ws?clientId={CLIENT_ID}")

    image_files = sorted([
        f for f in os.listdir(SOURCE_IMAGES_DIR)
        if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))
    ])

    for idx, filename in enumerate(image_files, 1):

        workflow = json.loads(json.dumps(base_workflow))
        uploaded_filename = upload_image(SOURCE_IMAGES_DIR + '/' + filename, SERVER_ADDRESS)
        workflow[LOAD_IMAGE_NODE_ID]["inputs"]["image"] = uploaded_filename

        # Optional: preserve original filename in output prefix
        stem = os.path.splitext(filename)[0]
        #if SAVE_IMAGE_NODE_ID in workflow:
            #workflow[SAVE_IMAGE_NODE_ID]["inputs"]["filename_prefix"] = f"batch/{stem}"

        print(f"[{idx}/{len(image_files)}] Processing {filename}...")
        response = queue_prompt(workflow)
        prompt_id = response["prompt_id"]

        wait_for_completion(ws, prompt_id)
        
        output_filename = os.path.join(OUTPUT_IMAGES_DIR, f"{stem}.png")
        save_outputs_to_custom_dir(prompt_id, output_filename, SERVER_ADDRESS)

    ws.close()
    print("Batch processing complete.")


if __name__ == "__main__":
    main()

