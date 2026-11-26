# VirtualFit AI - Virtual T-Shirt Try-On

A beginner-level 2D garment overlay app. Upload a photo or use your webcam, pick a
T-shirt, and the app detects your shoulders with **MediaPipe Pose**, fits the shirt to
your shoulder width, and alpha-blends it onto the photo. Built with Python, OpenCV,
MediaPipe, NumPy, Pillow and Streamlit. No GPU or paid API needed.

> This is a simple 2D overlay, not photorealistic clothing simulation. Use front-facing
> photos with both shoulders visible.

## Features
- Photo upload (JPG / JPEG / PNG) with validation, a clear error for unsupported files, and preview
- Webcam capture (browser camera, plus an OpenCV fallback button)
- Shoulder detection, with clear messages when no person or shoulders are found
- Four transparent T-shirts: black, white, red, blue (thumbnails in the sidebar)
- Shirt size follows shoulder width (aspect ratio preserved) and tilts with the shoulder line
- Size, up/down and tilt controls; optional display of detected shoulder points
- Original and try-on side by side, Reset button, PNG / JPG download

## Screenshots

### Photo upload try-on
![Upload try-on](screenshots/01_upload_tryon.png)

### Webcam try-on
![Webcam try-on](screenshots/02_webcam_tryon.png)

### Downloaded result (PNG and JPG)
![Downloaded PNG](screenshots/03_downloaded_result_png.png)
![Downloaded JPG](screenshots/03_downloaded_result_jpg.jpg)

### Error handling: no person detected
![No person detected](screenshots/04_no_person.png)

### Error handling: unsupported file
![Unsupported file](screenshots/05_unsupported_file.png)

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
Use Python 3.10 or 3.11 (the versions the assignment recommends). Developed and tested on
Windows with Python 3.11.9.

### MediaPipe note
Newer MediaPipe releases removed the classic `mp.solutions.pose` API. This project
supports both: with an older release it uses `mp.solutions.pose`; with a newer one it
uses the Tasks API and **downloads a small model file (about 6 MB) to `assets/models/` on
first run**, so the first run needs internet. If you are offline or the download fails,
either save the model manually (the app shows the URL and path) or install the classic API:
```bash
pip install mediapipe==0.10.14 "numpy<2" opencv-python==4.10.0.84
```

## How to use
1. Choose **Upload photo** or **Webcam** in Step 1.
2. Pick a T-shirt in the sidebar.
3. Check the try-on result in Step 2. Adjust **Size**, **Move up / down** and **Tilt** if needed.
4. In Step 3, choose PNG or JPG and click **Download**.
5. Click **Reset** to start again.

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
│   ├── __init__.py
│   ├── camera.py           webcam capture + upload validation
│   ├── pose_detection.py   MediaPipe Pose, shoulder landmarks, validation
│   ├── garment.py          load / resize / rotate garments
│   └── overlay.py          placement maths + alpha blending
├── scripts/generate_tshirts.py   regenerates the shirt PNGs
├── tests/test_virtualfit.py      automated tests
├── output/                 generated files (kept with .gitkeep)
└── screenshots/            screenshots used in this README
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
pip install pytest
python -m pytest tests
```
Latest run on Windows, Python 3.11.9: **27 passed, 0 failed, 0 skipped.**
See `TEST_RESULTS.md` for the full results of the nine assignment test cases (TC-01 to TC-09).

## Limitations
- 2D overlay only: no cloth deformation, body segmentation or arm/hand occlusion.
- Works best with front-facing photos, good lighting and both shoulders visible.
- Some of the original clothing may show at the collar and sleeves.

## Troubleshooting
- **Camera does not open**: allow browser camera access and close other apps using the camera
  (Teams, Zoom, Camera). The OpenCV fallback button needs the camera to be free.
- **"No person detected"**: use a well-lit, front-facing photo with both shoulders in frame.
- **"Unsupported file type"**: upload a JPG, JPEG or PNG image.
- **Shirt looks too big or small**: use the *Size* slider in the sidebar.
- **First run fails to load the pose model**: connect to the internet once, or see the MediaPipe note above.