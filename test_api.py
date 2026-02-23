import requests
import io
from PIL import Image

def test():
    try:
        # 1. Health
        print("Testing Health Endpoint...")
        r = requests.get("http://localhost:8100/api/health")
        print(f"Status: {r.status_code}")
        print(f"Response: {r.json()}")
        
        # 2. Simulate Upload (Blank Image)
        print("\nTesting OCR Endpoint with blank image...")
        img = Image.new('RGB', (300, 300), color = 'white')
        img_byte_arr = io.BytesIO()
        img.save(img_byte_arr, format='PNG')
        img_byte_arr.seek(0)
        
        files = {'image': ('test.png', img_byte_arr, 'image/png')}
        r = requests.post("http://localhost:8100/api/extract/ingredients", files=files)
        print(f"Status: {r.status_code}")
        if r.status_code == 200:
            print("OCR Success (as expected for blank image, should run without crash)")
            print(f"Processing MMS: {r.json()['processing_time_ms']}")
        else:
            print(f"OCR Failed: {r.text}")

    except Exception as e:
        print(f"Test failed: {e}")

if __name__ == "__main__":
    test()
