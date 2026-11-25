# VirtualFit AI - Virtual T-Shirt Try-On

A beginner-level 2D garment overlay app. Upload a photo or use your webcam, pick a
T-shirt, and the app detects your shoulders with **MediaPipe Pose**, fits the shirt to
your shoulder width, and alpha-blends it onto the photo. Built with Python, OpenCV,
MediaPipe, NumPy, Pillow and Streamlit. No GPU or paid API needed.

> This is a simple 2D overlay, not photorealistic clothing simulation. Use front-facing
> photos with both shoulders visible.

## Features
- Photo upload (JPG / JPEG / PNG) with validation and preview
- Webcam capture (browser camera, plus an OpenCV fallback button)
- Shoulder detection with clear error messages when no person / shoulders are found
- Four transparent T-shirts: black, white, red, blue (thumbnails in the sidebar)
- Shirt size follows shoulder width (aspect ratio preserved) and tilts with the shoulder line
- Size, up/down and tilt controls; optional display of detected shoulder points
- Original vs. try-on side by side, Reset button, PNG / JPG download

## Setup
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```
Use Python 3.10 or 3.11 (the versions the assignment recommends).

### MediaPipe note
Newer MediaPipe releases removed the classic `mp.solutions.pose` API. This project
supports both: with an older release it uses `mp.solutions.pose`; with a newer one it
uses the Tasks API and **downloads a small model file (about 6 MB) to `assets/models/` on
first run**, so the first run needs internet. If you are offline or the download fails,
either save the model manually (the app shows the URL and path) or install the classic API:
```bash
pip install mediapipe==0.10.14 "numpy<2" opencv-python==4.10.0.84
```

## Project structure
```
VirtualFit-AI/
├── app.py                  Streamlit UI, coordinates the modules
├── requirements.txt
├── README.md
├── TEST_RESULTS.md
├── .gitignore
├── assets/tshirts/         tshirt_black / white / red / blue .png (transparent)
├── modules/
│   ├── camera.py           webcam capture + upload validation
│   ├── pose_detection.py   MediaPipe Pose, shoulder landmarks, validation
│   ├── garment.py          load / resize / rotate garments
│   └── overlay.py          placement maths + alpha blending
├── scripts/generate_tshirts.py   regenerates the shirt PNGs
├── tests/test_virtualfit.py      automated tests
├── output/  screenshots/
```

## How it works
1. **Input**: the image is decoded, validated, EXIF-rotated and capped at 1280 px.
2. **Pose**: MediaPipe returns landmarks 11 and 12 (shoulders); they are converted to pixels.
   `shoulder width = distance between them`.
3. **Resize**: garment width = shoulder width x 1.15 / 0.54 x user scale (0.54 = how wide the
   shirt's shoulders are relative to its image; see `modules/garment.py`).
4. **Position**: the shirt's shoulder line is anchored to the midpoint between the shoulders,
   rotated by the shoulder tilt. Parts outside the image are cropped, never crash.
5. **Blend**: `result = alpha * shirt + (1 - alpha) * photo` per pixel (NumPy).

## Using your own T-shirt images
Drop transparent PNGs named `tshirt_<name>.png` into `assets/tshirts/`. If the shoulder
seams are not 54% of the image width apart, or the shoulder line is not 13% from the top,
adjust `SHOULDER_WIDTH_RATIO` and `ANCHOR_Y_RATIO` in `modules/garment.py`.

## Tests
```bash
python -m unittest discover -s tests -v
```
See `TEST_RESULTS.md` for results and the manual test checklist.

## Troubleshooting
- **Camera does not open**: allow browser camera access; close other apps using the camera.
- **"No person detected"**: use a well-lit, front-facing photo with both shoulders in frame.
- **Shirt looks too big or small**: use the *Size* slider in the sidebar.
