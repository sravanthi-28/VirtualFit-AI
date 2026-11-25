# Test Results

Automated run: `python -m unittest discover -s tests -v` (Python 3.12, sandbox without internet)
Result: **27 tests, 25 passed, 2 skipped, 0 failed.**
The 2 skipped tests need the MediaPipe pose model, which could not be downloaded in the sandbox.

| ID | Scenario | Status | How verified |
|----|----------|--------|--------------|
| TC-01 | Upload valid JPG/PNG | Pass (automated) | `UploadValidation.test_valid_png / test_valid_jpg` |
| TC-02 | Upload unsupported file | Pass (automated) | garbage, empty and GIF bytes raise a friendly error |
| TC-03 | Start webcam | **To do (manual)** | needs a real camera |
| TC-04 | Capture photograph | **To do (manual)** | needs a real camera |
| TC-05 | Person faces camera, shoulders detected | **To do (manual)** | landmark maths tested with simulated landmarks; real detection must be run on your machine |
| TC-06 | Select each T-shirt | Pass (automated) | all four PNGs load as transparent RGBA |
| TC-07 | Generate try-on | Pass (automated) | overlay placed on a synthetic figure, incl. rotation and edge cropping |
| TC-08 | No person / landmarks missing | Partly automated | low visibility, off-image and tiny shoulders rejected with messages; "no person" on a blank image runs once the pose model is available |
| TC-09 | Download result | **To do (manual)** | PNG/JPG encoding is in `app.py`; click-test the button |

## Manual checklist (fill in after running `streamlit run app.py`)
- [ ] TC-03 / TC-04 webcam opens and captures a still
- [ ] TC-05 both shoulder points appear (tick "Show detected shoulder points")
- [ ] TC-08 a photo with no person shows a warning, no crash
- [ ] TC-09 PNG and JPG downloads open correctly
- [ ] Add screenshots to `screenshots/`
