
from pathlib import Path
import os
import tempfile

import cv2
import numpy as np
import pygame

try:
    from moviepy import VideoFileClip
except ImportError:
    from moviepy.editor import VideoFileClip


# ==========================================
# LUCIFER AI - TINY COLOUR DOT EYES
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
VIDEO_PATH = BASE_DIR / "eyes.mp4"

# Tiny dot display settings
COLS = 240
CELL_W = 5
CELL_H = 8
FONT_SIZE = 7

DISPLAY_FPS = 60

# Small dot-style character ramp
ASCII_CHARS = "  ..,,::--==++**##%%@@"

# Colour quality
COLOR_STEP = 24
CONTRAST = 1.15

BLACK = (0, 0, 0)


# ==========================================
# ORIGINAL VIDEO MUSIC
# ==========================================

def extract_audio():

    clip = None
    audio_path = None

    try:
        print("Extracting original music...")

        clip = VideoFileClip(str(VIDEO_PATH))

        if clip.audio is None:
            print("No music found.")
            return None

        temp = tempfile.NamedTemporaryFile(
            suffix=".wav",
            delete=False
        )

        audio_path = temp.name
        temp.close()

        clip.audio.write_audiofile(
            audio_path,
            fps=44100,
            nbytes=2,
            codec="pcm_s16le",
            logger=None
        )

        print("Original music ready!")

        return audio_path

    except Exception as error:

        if audio_path and os.path.exists(audio_path):
            os.remove(audio_path)

        print("Audio error:", error)
        return None

    finally:

        if clip is not None:
            clip.close()


# ==========================================
# VIDEO TO TINY COLOUR ASCII
# ==========================================

def convert_frame(frame, rows, clahe):

    # Convert to LAB for controlled contrast
    lab = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2LAB
    )

    l_channel, a_channel, b_channel = cv2.split(lab)

    # Improve eye details without destroying colour
    l_channel = clahe.apply(l_channel)

    lab = cv2.merge(
        (l_channel, a_channel, b_channel)
    )

    enhanced = cv2.cvtColor(
        lab,
        cv2.COLOR_LAB2BGR
    )

    # Slight contrast adjustment
    enhanced = cv2.convertScaleAbs(
        enhanced,
        alpha=CONTRAST,
        beta=-10
    )

    # Resize original colour image
    small = cv2.resize(
        enhanced,
        (COLS, rows),
        interpolation=cv2.INTER_AREA
    )

    # Brightness determines dot density
    gray = cv2.cvtColor(
        small,
        cv2.COLOR_BGR2GRAY
    )

    normalized = np.clip(
        gray.astype(np.float32) / 255.0,
        0,
        1
    )

    normalized = np.power(
        normalized,
        0.95
    )

    indexes = (
        normalized * (len(ASCII_CHARS) - 1)
    ).astype(np.uint8)

    # Preserve original RGB colours
    rgb = cv2.cvtColor(
        small,
        cv2.COLOR_BGR2RGB
    )

    return indexes, rgb


# ==========================================
# COLOUR CHARACTER CACHE
# ==========================================

def render_character(
    font,
    cache,
    char_index,
    rgb
):

    r, g, b = map(int, rgb)

    # Reduce colour combinations for better FPS
    qr = min(255, (r // COLOR_STEP) * COLOR_STEP)
    qg = min(255, (g // COLOR_STEP) * COLOR_STEP)
    qb = min(255, (b // COLOR_STEP) * COLOR_STEP)

    key = (char_index, qr, qg, qb)

    if key not in cache:

        character = ASCII_CHARS[char_index]

        cache[key] = font.render(
            character,
            True,
            (qr, qg, qb)
        )

    return cache[key]


# ==========================================
# MAIN APPLICATION
# ==========================================

def main():

    audio_path = None
    pygame.init()

    try:

        print("\n================================")
        print("       LUCIFER AI ONLINE")
        print("       TINY COLOUR DOT EYES")
        print("================================\n")

        if not VIDEO_PATH.is_file():
            raise FileNotFoundError(
                f"Video not found: {VIDEO_PATH}"
            )

        # Open video
        cap = cv2.VideoCapture(
            str(VIDEO_PATH)
        )

        if not cap.isOpened():
            raise ValueError("Cannot open eyes.mp4")

        source_fps = cap.get(
            cv2.CAP_PROP_FPS
        )

        if not np.isfinite(source_fps) or source_fps <= 0:
            source_fps = 30.0

        source_fps = min(source_fps, 60.0)

        original_w = int(
            cap.get(cv2.CAP_PROP_FRAME_WIDTH)
        )

        original_h = int(
            cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
        )

        if original_w <= 0 or original_h <= 0:
            raise ValueError("Invalid video dimensions.")

        # Keep original aspect ratio
        rows = max(
            1,
            round(
                COLS * original_h * CELL_W /
                (original_w * CELL_H)
            )
        )

        print("Processing settings:")
        print("Columns:", COLS)
        print("Rows:", rows)
        print("Video FPS:", source_fps)

        # Audio
        try:
            pygame.mixer.init(
                frequency=44100,
                size=-16,
                channels=2,
                buffer=1024
            )
        except pygame.error as error:
            print("Audio unavailable:", error)

        audio_path = extract_audio()

        # Display
        window_width = COLS * CELL_W
        window_height = rows * CELL_H

        screen = pygame.display.set_mode(
            (window_width, window_height)
        )

        pygame.display.set_caption(
            "LUCIFER AI - TINY COLOUR DOT EYES"
        )

        clock = pygame.time.Clock()

        # Tiny thin font
        font = pygame.font.SysFont(
            "Consolas",
            FONT_SIZE,
            bold=False
        )

        # Contrast enhancement
        clahe = cv2.createCLAHE(
            clipLimit=1.5,
            tileGridSize=(8, 8)
        )

        character_cache = {}

        # Start original music
        if audio_path:

            try:
                pygame.mixer.music.load(
                    audio_path
                )

                pygame.mixer.music.play()

                print("Original music playing!")

            except pygame.error as error:
                print("Music error:", error)

        print("\nLUCIFER EYES ACTIVATED!")

        # ==================================
        # ANIMATION LOOP
        # ==================================

        running = True
        frame_timer = 0.0
        frame_duration = 1.0 / source_fps

        current_frame = None

        while running:

            dt = clock.tick(DISPLAY_FPS) / 1000.0
            frame_timer += dt

            for event in pygame.event.get():

                if event.type == pygame.QUIT:
                    running = False

                elif event.type == pygame.KEYDOWN:

                    if event.key == pygame.K_ESCAPE:
                        running = False

            # Read next video frame
            if current_frame is None or frame_timer >= frame_duration:

                success, frame = cap.read()

                if not success:

                    # Loop video
                    cap.set(
                        cv2.CAP_PROP_POS_FRAMES,
                        0
                    )

                    success, frame = cap.read()

                if not success:
                    raise ValueError("Cannot read video frame.")

                current_frame = convert_frame(
                    frame,
                    rows,
                    clahe
                )

                frame_timer = 0.0

            indexes, colors = current_frame

            screen.fill(BLACK)

            # Draw tiny coloured dots
            for row in range(rows):

                for col in range(COLS):

                    index = int(
                        indexes[row, col]
                    )

                    # Keep darkest pixels black
                    if index <= 1:
                        continue

                    rgb = colors[row, col]

                    surface = render_character(
                        font,
                        character_cache,
                        index,
                        rgb
                    )

                    screen.blit(
                        surface,
                        (
                            col * CELL_W,
                            row * CELL_H
                        )
                    )

            pygame.display.flip()

    except Exception as error:

        print("\nERROR:", error)

    finally:

        try:
            if 'cap' in locals():
                cap.release()

            pygame.mixer.music.stop()
            pygame.quit()

        except Exception:
            pass

        if audio_path and os.path.exists(audio_path):

            try:
                os.remove(audio_path)
            except OSError:
                pass

        print("\nLUCIFER OFFLINE")
        input("Press Enter to close...")


if __name__ == "__main__":
    main()
