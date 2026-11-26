# Test Results

**Environment:** Windows, Python 3.11.9, Streamlit, MediaPipe Pose, OpenCV, pytest 9.2.0
**Date:** 2026-11-26

## Automated tests

Command: `python -m pytest tests`

Result: **27 passed, 0 failed, 0 skipped** (4.52 s)

The two tests that were skipped in the earlier sandbox run (they need the MediaPipe pose
model) now run and pass on a real machine.

## Test cases from the assignment

| ID | Scenario | Expected result | Status | How verified |
|----|----------|-----------------|--------|--------------|
| TC-01 | Upload valid JPG/PNG | Image loads and is previewed | **Pass** | Automated (`UploadValidation`) and manual: uploaded `pic.jpeg` in the app |
| TC-02 | Upload unsupported file | Validation error is shown | **Pass** | Automated (garbage, empty and GIF bytes) and manual: uploading a `.pdf` shows "Unsupported file type (.pdf). Please upload a JPG, JPEG or PNG image." |
| TC-03 | Start webcam | Camera opens successfully | **Pass** | Manual: Webcam mode opens the browser camera |
| TC-04 | Capture photograph | A still image is captured | **Pass** | Manual: captured a still, which loaded in the app |
| TC-05 | Person faces camera | Shoulder landmarks are detected | **Pass** | Manual: front-facing upload and webcam photos; the shirt is fitted to the detected shoulder line |
| TC-06 | Select each T-shirt | Selected garment is loaded | **Pass** | Automated (all four PNGs load as transparent RGBA) and manual: black, blue, red and white all selected |
| TC-07 | Generate try-on | Garment overlays on the image | **Pass** | Automated (overlay on a synthetic figure) and manual: original and try-on shown side by side |
| TC-08 | No person / landmarks missing | Graceful error or retry message | **Pass** | Manual: a landscape photo shows "No person detected..." with no crash; automated tests cover low visibility, off-image and tiny shoulders |
| TC-09 | Download result | Final image is saved successfully | **Pass** | Manual: downloaded `virtualfit_red.png` and a black-shirt JPG; both open and match the preview |

**Summary: 9 of 9 test cases passed.**

## Screenshots

| Test | File |
|------|------|
| Upload try-on (TC-01, TC-05, TC-07) | `screenshots/01_upload_tryon.png` |
| Webcam try-on (TC-03, TC-04) | `screenshots/02_webcam_tryon.png` |
| Downloaded result (TC-09) | `screenshots/03_downloaded_result_png.png`, `screenshots/03_downloaded_result_jpg.jpg` |
| No person detected (TC-08) | `screenshots/04_no_person.png` |
| Unsupported file (TC-02) | `screenshots/05_unsupported_file.png` |

## Notes
- Front-facing photos with both shoulders visible work best.
- The overlay is 2D, so some of the original clothing can show at the collar and sleeves.
- The OpenCV fallback capture button needs the camera to be free (not in use by the browser,
  Teams, Zoom or the Camera app). Webcam testing above used the browser camera widget.