# 1D Pong for two buttons and a LED strip with 144 NeoPixels
#

import time
import board
import digitalio
import neopixel
import pwmio
import random
import rainbowio

# --- Configuration ---

BTN_P1_PIN = board.IO6   # GREEN: Button Player 1 (Start of LED Strip)
BTN_P2_PIN = board.IO7   # BLUE:  Button Player 2 (End of LED Strip)
LED_P1_PIN = board.IO0   # Button LED for Player 1
LED_P2_PIN = board.IO1   # Button LED for Player 2
BUZZER_PIN = board.IO3   # Pin for passive Piezo-Buzzer
PIXEL_PIN = board.IO10   # Data Pin for NeoPixel

NUM_PIXELS = 144         # Number NeoPixels on LED Strip (60)
BRIGHTNESS = 0.2         # Brightness (0.0 thru 1.0) - less power usage


# --- Colors (R, G, B) ---

COLOR_BG = (0, 0, 0)
COLOR_BALL = (255, 255, 255)   # white
COLOR_SCORE_P1 = (0, 40, 0)    # dark green
COLOR_SCORE_P2 = (0, 0, 40)    # dark blue
COLOR_ZONE_P1 = (0, 255, 0)    # light green
COLOR_ZONE_P2 = (0, 100, 255)  # light blue
COLOR_MISS = (255, 0, 0)       # red
COLOR_BONUS = (255, 255, 0)    # yellow

# --- Initialization ---

import audio_pong as audio_pwm

pixels = neopixel.NeoPixel(PIXEL_PIN, NUM_PIXELS, brightness=BRIGHTNESS, auto_write=False)

btn_p1 = digitalio.DigitalInOut(BTN_P1_PIN)
btn_p1.switch_to_input(pull=digitalio.Pull.UP)

btn_p2 = digitalio.DigitalInOut(BTN_P2_PIN)
btn_p2.switch_to_input(pull=digitalio.Pull.UP)

led_p1 = digitalio.DigitalInOut(LED_P1_PIN)
led_p1.switch_to_output(False)

led_p2 = digitalio.DigitalInOut(LED_P2_PIN)
led_p2.switch_to_output(False)

# --- Game variables ---

class Game():

    def __init__(self):
        self.start_speed = 0.05       # Start Delay (Seconds per LED, snaller = faster)
        self.max_speed = 0.01         # Shortest Delay
        self.speed_increment = 0.95   # Speed Increment at each Hit
        self.bonus_increment = 0.85   # Speed Increment for perfect Hit
        self.win_score = 10           # Score Points needed for WIN (5)    
        self.hue = 0                  # used for rainbow effects
        self.reset()

    def reset(self):
        self.game_over = True
        # 1 = direction to P2, -1 = direction to P1
        self.direction = 0
        self.ball_pos = NUM_PIXELS//2
        self.speed = self.start_speed
        self.last_move = time.monotonic()

# HIT_ZONE_SIZE = 8     # size of Hit Zone at both Ends (10)
# BONUS_ZONE = 3        # subset of Hit Zone (used for perfect hits)
Paddles = ( (10, 4), (8, 3), (8, 3), (8, 3),
                     (6, 2), (6, 2), (6, 2),
                     (4, 1), (4, 1), (4, 1),
                     (4, 1), (4, 1), (4, 1), )

# --- Player variables ---

class Player():
    
    def __init__(self):
        self.reset()

    def reset(self):
        self.score = 0
        self.hit_zone = Paddles[self.score][0]
        self.bonus_zone = Paddles[self.score][1]
        self.button = True
        self.previous = True
    
    def increment_score(self):
        self.score += 1
        self.hit_zone = Paddles[self.score][0]
        self.bonus_zone = Paddles[self.score][1]

player1 = Player()
player2 = Player()

pong = Game()

# --- Functions ---

def show_score():
    """Show the current game score in the middle of the LED strip"""

    # show scored points in the middle of the Strip
    for i in range(player1.score):
        if i < NUM_PIXELS // 2:
            j = NUM_PIXELS//2 - 1 - i
            pixels[j] = COLOR_SCORE_P1
    for i in range(player2.score):
        if (NUM_PIXELS - 1 - i) >= NUM_PIXELS // 2:
            j = NUM_PIXELS//2 + i
            pixels[j] = COLOR_SCORE_P2


def do_game_over():
    win_color = COLOR_SCORE_P1 if player1.score >= pong.win_score else COLOR_SCORE_P2
    pixels.fill(win_color)
    pixels.show()
    audio_pwm.sfx_win()

    # flash the winner color
    for _ in range(3):
        pixels.fill(win_color)
        pixels.show()
        time.sleep(0.2)
        pixels.fill(COLOR_BG)
        pixels.show()
        time.sleep(0.2)

    # prepare new game
    pong.reset()


def show_score_and_reset(scorer):
    """Show the current game score, play Sounds, and start the next round"""

    # If error: short red Flash and error Sound
    pixels.fill(COLOR_MISS)
    pixels.show()
    audio_pwm.sfx_miss()

    # show game score
    pixels.fill(COLOR_BG)
    show_score()
    pixels.show()
    time.sleep(1.0)

    # Check for winning situation
    if player1.score >= pong.win_score or player2.score >= pong.win_score:
        do_game_over()

    # place Ball for next round at the looser's paddle
    pong.speed = pong.start_speed
    if scorer == 1:
        pong.ball_pos = NUM_PIXELS - 2
        pong.direction = -1
    else:
        pong.ball_pos = 1
        pong.direction = 1


def draw_board(clear=True):
    """Draw Hit zones, Ball and Score"""
    if clear:
        pixels.fill(COLOR_BG)

    # draw Score in the middle of the Strip
    show_score()
    
    # draw Hit zones at both ends of the Strip
    for i in range(player1.hit_zone):
        pixels[i] = COLOR_ZONE_P1
    for j in range(player1.bonus_zone):
        pixels[j] = COLOR_BONUS

    for i in range(player2.hit_zone):
        pixels[NUM_PIXELS - 1 - i] = COLOR_ZONE_P2
    for j in range(player2.bonus_zone):
        pixels[NUM_PIXELS - 1 - j] = COLOR_BONUS

    # draw Ball
    if 0 <= pong.ball_pos < NUM_PIXELS:
        pixels[pong.ball_pos] = COLOR_BALL
       
    pixels.show()


# --- Init Game and play Game ---

def init_game():
    player1.reset()
    player2.reset()

    pong.reset()
    while pong.direction == 0:
        pong.direction = random.randint(-1, 1)

def play_game():
    now = time.monotonic()
   
    # read Button states (False = pressed, due to Pull-Up)
    player1.button = btn_p1.value
    player2.button = btn_p2.value
    p1_pressed = (not player1.button) and player1.previous
    p2_pressed = (not player2.button) and player2.previous
    player1.previous = player1.button
    player2.previous = player2.button

    # Check Player 1 (Green)
    if pong.direction == -1:
        # illuminate player 1 button
        led_p1.value = True
        led_p2.value = False

        if p1_pressed:
            if pong.ball_pos < player1.hit_zone:
                # Hit! Ball gets faster if near the border
                pong.direction = 1
                is_perfect = (pong.ball_pos < player1.bonus_zone)
                speedup = pong.bonus_increment if is_perfect else pong.speed_increment
                pong.speed = max(pong.max_speed, pong.speed * speedup)
                audio_pwm.sfx_hit(perfect=is_perfect)
            else:
                # early press -> Point for Player 2
                player2.increment_score()
                show_score_and_reset(scorer=2)
                pong.last_move = time.monotonic()
                return

    # Check Player 2 (Blue)
    if pong.direction == 1:
        # illuminate player 2 button
        led_p2.value = True
        led_p1.value = False

        if p2_pressed:
            if pong.ball_pos >= NUM_PIXELS - player2.hit_zone:
                # Hit!
                pong.direction = -1
                is_perfect = (pong.ball_pos >= NUM_PIXELS - player2.bonus_zone)
                speedup = pong.bonus_increment if is_perfect else pong.speed_increment
                pong.speed = max(pong.max_speed, pong.speed * speedup)
                audio_pwm.sfx_hit(perfect=is_perfect)
            else:
                # early press -> Point for Player 1
                player1.increment_score()
                show_score_and_reset(scorer=1)
                pong.last_move = time.monotonic()
                return

    # move Ball after current pause has passed
    if now - pong.last_move >= pong.speed:
        pong.ball_pos += pong.direction
        pong.last_move = now

        # check if Ball has run outside
        if pong.ball_pos < 0:
            player2.increment_score()
            show_score_and_reset(scorer=2)
            pong.last_move = time.monotonic()
        elif pong.ball_pos >= NUM_PIXELS:
            player1.increment_score()
            show_score_and_reset(scorer=1)
            pong.last_move = time.monotonic()
        else:
            draw_board()

# --- auxiliary functions ---

def animate_rainbow(hue):
    middle = NUM_PIXELS//2
    for i in range(middle):
        h = 6*(hue-i) % 256
        color = rainbowio.colorwheel(h)
        pixels[middle+i] = color
        pixels[middle-i] = color

def wait_for_players():
    time.sleep(0.1)
    init_game()
    
    # illuminate both button LEDs
    led_p1.value = True
    led_p2.value = True
    animate_rainbow(pong.hue)
    pong.hue += 1
    draw_board(clear=False)

    # check any key press --> then start game
    if not btn_p1.value or not btn_p2.value:
        audio_pwm.sfx_init()
        pong.game_over = False
        led_p1.value = False
        led_p2.value = False


# --- Main loop ---

while True:
    if pong.game_over:
        wait_for_players()
    else:
        play_game()

