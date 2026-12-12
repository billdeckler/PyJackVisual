#! /usr/bin/env python3

import os
import jack
import numpy as np
import pygame
import FadeColors

fades = FadeColors.fades.copy()

cwd = os.path.dirname(os.path.realpath(__file__)) + "/"

WIN_DIMS = (512, 512)
CENTER = (WIN_DIMS[0] // 2, WIN_DIMS[1] // 2)

TL = (0, 0)
TR = (WIN_DIMS[0], 0)
BL = (0, WIN_DIMS[1])
BR = WIN_DIMS

FPS = 20

LINE_WIDTH = 2

# 1. Initialize Pygame Mixer with standard settings
pygame.init()

SAMPLE_RATE = 48000
SAMPLE_SIZE = 1024

pygame.mixer.pre_init(frequency=SAMPLE_RATE, size=-16, channels=2, buffer=SAMPLE_SIZE)
pygame.mixer.init()

# Create a Pygame window for visualization/controls
screen = pygame.display.set_mode(WIN_DIMS)
pygame.display.set_caption("JACK & Pygame Visualizer")
clock = pygame.time.Clock()

# 2. Setup the JACK Client
client = jack.Client("PygameJackVis")

if client.status.server_started:
    print("JACK server was started automatically.")

# Register an input port
input_port_L = client.inports.register("input_L")
input_port_R = client.inports.register("input_R")

"""
try:
    client.connect("USB-BH209A Analog Stereo:monitor_FL", "PygameJackVis:input_L")
    client.connect("USB-BH209A Analog Stereo:monitor_FR", "PygameJackVis:input_R")

    print("\nConnected to: USB-BH209A Analog Stereo\n")

except jack.JackError as e:
    print(f"\nSomething's fucked up!\n{e}\n")
"""

try:
    client.connect("Built-in Audio Analog Stereo:monitor_FL", "PygameJackVis:input_L")
    client.connect("Built-in Audio Analog Stereo:monitor_FR", "PygameJackVis:input_R")

    print("\nConnected to: Built-in Audio Analog Stereo\n")

except jack.JackError as e:
    print(f"\nMutherfucker!\n{e}\n")

# Global variable to safely pass audio data from the JACK thread to the Pygame thread
latest_audio_buffer_L = np.zeros(SAMPLE_SIZE, dtype=np.float32)
latest_audio_buffer_R = np.zeros(SAMPLE_SIZE, dtype=np.float32)


@client.set_process_callback
def process(frames):
    global latest_audio_buffer_L, latest_audio_buffer_R
    # Read raw float32 buffer directly from JACK [-1.0, 1.0]
    buffer_L = input_port_L.get_array()
    buffer_R = input_port_R.get_array()

    # Store a copy for our Pygame loop to read
    latest_audio_buffer_L = buffer_L.copy()
    latest_audio_buffer_R = buffer_R.copy()


LCENT = WIN_DIMS[1] // 4
RCENT = WIN_DIMS[1] * 3 // 4

# 3. Activate JACK Client
with client:
    for port in client.get_ports():
        print(port)

    cover_surf = pygame.image.load(f"{cwd}VisualCover.png")
    cover_rect = cover_surf.get_rect()

    cover_rect.topleft = (0, 0)

    # Main Pygame Event Loop

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # Grab a snapshot of the current audio data
        audio_data_L = latest_audio_buffer_L
        audio_data_R = latest_audio_buffer_R

        # Calculate Peak Volume (or perform FFT for visualizers)
        peak_L = audio_data_R
        peak_R = audio_data_R

        abs_peak_L = np.abs(peak_L)
        abs_peak_R = np.abs(peak_R)

        # --- Draw Pygame Graphics ---
        screen.fill("black")

        x_L = range(0, peak_L.size-1, 2)
        x_R = range(0, peak_R.size-1, 2)

        for i in x_L:
            if i > 1:
                if peak_L[i] < -1.0:
                    peak_L[i] = - 1.0
                elif peak_L[i] > 1.0:
                    peak_L[i] = 1.0

                y_L = int(LCENT + peak_L[i] * WIN_DIMS[1] // 4)
                y_L2 = int(LCENT + peak_L[i-2] * WIN_DIMS[1] // 4)

                iL = int(peak_L[i] * (len(fades) - 1))
                clr_L = fades[iL]

                pygame.draw.line(screen, clr_L, (i, y_L), (i-1, y_L2), LINE_WIDTH)

        for j in x_R:
            if j > 1:
                if peak_R[j] < -1.0:
                    peak_R[j] = - 1.0
                elif peak_R[j] > 1.0:
                    peak_R[j] = 1.0

                y_R = int(RCENT + peak_R[j] * WIN_DIMS[1] // 4)
                y_R2 = int(RCENT + peak_R[j-2] * WIN_DIMS[1] // 4)

                iR = int(peak_R[j] * (len(fades) - 1))
                clr_R = fades[iR]

                pygame.draw.line(screen, clr_R, (j, y_R), (j-1, y_R2), LINE_WIDTH)

        screen.blit(cover_surf, cover_rect)

        pygame.display.flip()
        clock.tick(FPS)

pygame.quit()
