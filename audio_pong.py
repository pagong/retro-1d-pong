# for 1D games

import board
import pwmio
import time

BUZZER_PIN = board.IO3   # Pin for passive Piezo-Buzzer

DUTY_CYCLE = 32768       # 50% On / Off (maximum loudness)
DUTY_CYCLE = 500

# --- AUDIO SYSTEM ---

# Setup PWM pin for the buzzer (starts silent with duty_cycle = 0)
buzzer = pwmio.PWMOut(BUZZER_PIN, duty_cycle=0, frequency=440, variable_frequency=True)

def play_tone(frequency, duration):
    # Plays a raw frequency tone for a targeted duration in seconds
    if frequency > 0:
        buzzer.frequency = frequency
        buzzer.duty_cycle = DUTY_CYCLE
        time.sleep(duration)
    buzzer.duty_cycle = 0          # Sound off

def sfx_init():
    """Game start sound"""
    play_tone(440, 0.08)
    play_tone(659, 0.12)

def sfx_hit(perfect=False):
    """Sound for normal or perfect Hit"""
    if perfect:
        play_tone(880, 0.04)
        play_tone(1320, 0.06)
    else:
        play_tone(523, 0.05)    # Pong-C5

def sfx_miss():
    """Descending Sound for early or late Hit"""
    play_tone(300, 0.1)
    play_tone(180, 0.2)

def sfx_win():
    """Short winner Fanfare"""
    melody = [(523, 0.1), (659, 0.1), (784, 0.1), (1047, 0.25), (784, 0.1), (1047, 0.35)]
    for freq, dur in melody:
        play_tone(freq, dur)
        time.sleep(0.03)
