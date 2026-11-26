"""VirtualFit AI - Virtual T-Shirt Try-On (Streamlit app).

This file only coordinates the modules:
  camera.py          -> get an image (upload / webcam)
  pose_detection.py  -> find the shoulders
  garment.py         -> load + resize the T-shirt
  overlay.py         -> position + alpha-blend it
Run with:  streamlit run app.py
"""
import hashlib
import io

import streamlit as st
from PIL import Image

from modules import camera, garment, overlay, pose_detection
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}
st.set_page_config(page_title="VirtualFit AI", page_icon="👕", layout="wide")


# ----------------------------------------------------------------- helpers
@st.cache_resource(show_spinner="Loading pose model...")
def get_detector():
    return pose_detection.PoseDetector()


@st.cache_data(show_spinner=False)
def get_garment_image(path_str: str):
    return garment.load_garment(path_str)


def reset_app():
    """Clear the current photo and every widget (new keys give fresh widgets)."""
    counter = st.session_state.get("reset_counter", 0) + 1
    st.session_state.clear()
    st.session_state["reset_counter"] = counter


def image_from_source(mode: str, counter: int):
    """Step 1: return an RGB array from the chosen input mode, or None."""
    if mode == "Upload photo":
        uploaded = st.file_uploader(
            "Upload a front-facing photo (JPG, JPEG or PNG)",
            key=f"upload_{counter}")          # no type=, so we show our own error
        if uploaded is None:
            return None

        ext = uploaded.name.rsplit(".", 1)[-1].lower() if "." in uploaded.name else ""
        if ext not in ALLOWED_EXTENSIONS:
            st.error(f"Unsupported file type (.{ext or 'unknown'}). "
                     "Please upload a JPG, JPEG or PNG image.")
            st.stop()  # also hides the blue "Upload a photo..." box

        try:
            return camera.decode_image_bytes(uploaded.getvalue())
        except camera.ImageInputError as exc:
            st.error(str(exc))
            st.stop()

    # Webcam mode
    snap = st.camera_input("Take a photo (allow camera access in your browser)",
                           key=f"cam_{counter}")
    if snap is not None:
        try:
            return camera.decode_image_bytes(snap.getvalue())
        except camera.ImageInputError as exc:
            st.error(str(exc))
            return None

    with st.expander("Browser camera not working? Capture with OpenCV (this computer only)"):
        if st.button("Capture with OpenCV", key=f"cv_btn_{counter}"):
            try:
                st.session_state["cv_image"] = camera.capture_frame()
            except camera.ImageInputError as exc:
                st.error(str(exc))
    return st.session_state.get("cv_image")


def encode_image(image_rgb, fmt: str) -> bytes:
    buffer = io.BytesIO()
    pil = Image.fromarray(image_rgb)
    if fmt == "PNG":
        pil.save(buffer, format="PNG")
    else:
        pil.save(buffer, format="JPEG", quality=95)
    return buffer.getvalue()


# --------------------------------------------------------------------- UI
counter = st.session_state.setdefault("reset_counter", 0)

st.title("👕 VirtualFit AI")
st.caption("Virtual T-shirt try-on: upload a photo or use your webcam, pick a shirt, download the result.")

garments = garment.list_garments()
if not garments:
    st.error("No T-shirt images found in assets/tshirts/. Run: python scripts/generate_tshirts.py")
    st.stop()

# Sidebar: garment selection + adjustments
with st.sidebar:
    st.header("1. Choose a T-shirt")
    labels = list(garments.keys())
    thumbs = [get_garment_image(str(garments[name])) for name in labels]
    st.image(thumbs, caption=labels, width=70)
    choice = st.radio("T-shirt", labels, key=f"garment_{counter}", horizontal=True)

    st.header("2. Fine-tune")
    scale = st.slider("Size", 0.7, 1.5, 1.0, 0.05, key=f"scale_{counter}")
    y_offset = st.slider("Move up / down", -0.3, 0.3, 0.0, 0.01, key=f"yoff_{counter}",
                         help="Negative moves the shirt up, positive moves it down.")
    auto_rotate = st.checkbox("Tilt shirt to match shoulders", value=True, key=f"rot_{counter}")
    show_landmarks = st.checkbox("Show detected shoulder points", value=False, key=f"lm_{counter}")
    st.button("Reset", on_click=reset_app, use_container_width=True)

st.subheader("Step 1: Provide a photo")
mode = st.radio("Input", ["Upload photo", "Webcam"], horizontal=True,
                label_visibility="collapsed", key=f"mode_{counter}")
image = image_from_source(mode, counter)

if image is None:
    st.info("Upload a photo or take a picture to begin. Use a front-facing photo with both shoulders visible.")
    st.stop()

# Detect the pose once per image (cached in session state by image hash).
image_hash = hashlib.md5(image.tobytes()).hexdigest()
if st.session_state.get("pose_hash") != image_hash:
    try:
        with st.spinner("Detecting shoulders..."):
            st.session_state["pose"] = get_detector().detect(image)
            st.session_state["pose_error"] = None
    except pose_detection.PoseDetectionError as exc:
        st.session_state["pose"] = None
        st.session_state["pose_error"] = str(exc)
    except Exception:  # never crash the app on an unexpected failure
        st.session_state["pose"] = None
        st.session_state["pose_error"] = "Something went wrong while analysing the image. Please try another photo."
    st.session_state["pose_hash"] = image_hash

pose = st.session_state.get("pose")
error = st.session_state.get("pose_error")

st.subheader("Step 2: Try-on result")
if pose is None:
    st.warning(error or "No pose detected. Please try another photo.")
    st.image(image, caption="Your photo", width=400)
    st.stop()

try:
    garment_img = get_garment_image(str(garments[choice]))
    result = overlay.generate_tryon(image, garment_img, pose, scale=scale,
                                    y_offset_ratio=y_offset, auto_rotate=auto_rotate)
except garment.GarmentError as exc:
    st.error(str(exc))
    st.stop()

original_view = pose_detection.draw_pose_debug(image, pose) if show_landmarks else image
col1, col2 = st.columns(2)
col1.image(original_view, caption="Original", use_container_width=True)
col2.image(result, caption=f"Try-on: {choice} T-shirt", use_container_width=True)
st.caption("Change the T-shirt or sliders in the sidebar to update the result instantly.")

st.subheader("Step 3: Download")
fmt = st.selectbox("Format", ["PNG", "JPG"], key=f"fmt_{counter}")
st.download_button(
    f"Download as {fmt}", data=encode_image(result, fmt),
    file_name=f"virtualfit_{choice.lower()}.{fmt.lower()}",
    mime="image/png" if fmt == "PNG" else "image/jpeg")
