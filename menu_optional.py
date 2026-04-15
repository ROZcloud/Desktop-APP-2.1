reset = False
from machine import Pin
import sys

programjumper = Pin(4, Pin.IN, Pin.PULL_DOWN)

# Jeśli zworka NIE jest założona (stan 1), zablokuj start
if programjumper.value() == 1:
    print("Safe Mode: Press ctrl + c")
    while True:
        pass # Tutaj skrypt "stoi" i nic więcej się nie dzieje


programjumper = Pin(5, Pin.IN, Pin.PULL_DOWN)

# Jeśli zworka NIE jest założona (stan 1), zablokuj start
if programjumper.value() == 1:
    print("Reset toogle!")
    reset = True


from machine import I2C, UART, PWM
from lcd_i2c import LCD
from rotary_irq_esp import RotaryIRQ
from rozmenu import MenuManager
import time
import os
from time import sleep
import machine
from lock import SafeLock
import ap_point
import gc
buzzer = PWM(Pin(17))
buzzer.duty(0)

def beep(freq=1000, duration=0.1):
    try:
        buzzer.freq(freq)
        buzzer.duty(512)
        time.sleep(duration)
        buzzer.duty(0)  # Wyłączenie wypełnienia
    except:
        # Na wypadek błędu PWM, wymuś stan niski na pinie
        buzzer.duty(0)

running = True
file_readed = False
i2c = I2C(0, sda=Pin(21), scl=Pin(22))
lcd = LCD(addr=0x27, cols=16, rows=2, i2c=i2c)
lcd.begin()
batteryi = [0x0E, 0x1F, 0x11, 0x11, 0x1F, 0x1F, 0x1F, 0x1F]
# Poprawna ikona dwóch strzałek (góra/dół)
network_icon = [
    0x04, #    #
    0x0E, #   ###
    0x15, #  # # #
    0x04, #    #
    0x04, #    #
    0x15, #  # # #
    0x0E, #   ###
    0x04  #    #
]
no_network = [0x04, 0x0E, 0x15, 0x04, 0x00, 0x0A, 0x04, 0x0A]
padlock_closed = [0x0E, 0x11, 0x11, 0x1F, 0x1B, 0x1B, 0x1F, 0x00]
unlock = [0x0E, 0x10, 0x10, 0x1F, 0x1B, 0x1B, 0x1F, 0x00]
enter_code = [0x00, 0x08, 0x04, 0x02, 0x04, 0x08, 0x0F, 0x00]
pixel = [0x1F, 0x1F, 0x1F, 0x1F, 0x1F, 0x1F, 0x1F, 0x1F]
g_force = {}
rot = RotaryIRQ(pin_num_clk=19, pin_num_dt=18, pull_up=True)
przycisk = Pin(2, Pin.IN, Pin.PULL_UP)
sf = SafeLock(rot)
webrepl_status = True
bad_pass = False
def copy_file(source, target):
    with open(source, 'rb') as f_src:
        with open(target, 'wb') as f_dst:
            while True:
                chunk = f_src.read(128) # Czytaj po 128 bajtów
                if not chunk:
                    break
                f_dst.write(chunk)
def open_my_safe():
    global bad_pass
    #lcd.clear()
    #lcd.print("Enter code")
    lcd.set_cursor(0, 1)
    # Kod: 7 lewo, 3 prawo, 5 lewo
    if sf.wait_for([7, -3, 5]):
        #lcd.print("OK")
        #time.sleep(1)
        lcd.create_char(3, padlock_closed)
        startscreen()
    else:
        #lcd.print("Error")
        #time.sleep(1)
        #open_my_safe()
        bad_pass = True
        lc_1()
def open_my_safe_1():
    lcd.clear()
    lcd.print("Enter code")
    lcd.set_cursor(0, 1)
    # Kod: 7 lewo, 3 prawo, 5 lewo
    if sf.wait_for([7, -3, 5]):
        lcd.print("OK")
        time.sleep(1)
        startscreen()
    else:
        lcd.print("Error")
        time.sleep(1)
        open_my_safe_1()
def deep_sleep_mode():
    lcd.clear()
    lcd.no_backlight()
    lcd.print("Sleeping now...")
    time.sleep(2) 
    try:
        import webrepl
        webrepl.stop()
    except:
        pass

    machine.deepsleep(0) 
def wait():
    # 1. Czekaj aż przycisk zostanie puszczony (na wypadek gdyby był wciśnięty wcześniej)
    while przycisk.value() == 0:
        time.sleep_ms(10)
    
    # 2. Czekaj na fizyczne wciśnięcie (stan niski)
    while przycisk.value() == 1:
        time.sleep_ms(10)
        
    # 3. Czekaj na puszczenie, żeby nie "przelecieć" przez kolejne menu
    while przycisk.value() == 0:
        time.sleep_ms(10)
def wifi_scan():
    lcd.print("Skanuje...")
    # Tu dodaj swój kod WiFi
    import time
    time.sleep(2)

def sys_info():
    lcd.print("Pocket Hacker 1")
    lcd.set_cursor(0, 1)
    lcd.print("RozOS 1.0")
    wait()
def exitp():
    global running
    lcd.print("Shell started")
    running = False
def exitd():
    global running
    running = False
def seriale():
    pass
def sm():
    lcd.clear()
    lcd.print("Serial Monitor")
    time.sleep(1)
    lcd.clear()
    
    line1 = ""
    line2 = ""
    
    while True:
        if uart.any():
            char = uart.read(1).decode('utf-8', 'ignore')
            
            if char == '\n' or char == '\r':
                # Przesuń linię 2 do góry, wyczyść dół
                line1 = line2
                line2 = ""
            else:
                line2 += char
                if len(line2) > 16: # Jeśli linia za długa, przesuń
                    line1 = line2[:16]
                    line2 = line2[16:]
            
            # Odśwież LCD
            lcd.clear()
            lcd.print(line1)
            lcd.set_cursor(0, 1)
            lcd.print(line2)
            
        # Wyjście z monitora przyciskiem enkodera
        if przycisk.value() == 0:
            break
      
def lc():
    lcd.print("     00:00   " + chr(2) + chr(1) + chr(3))
    wait()
    open_my_safe_1()
      
def lc_1():
    try:
        with open("backlight", "r") as f:
            backlight_state = f.read()
            if backlight_state == "False":
                lcd.no_backlight()
            else:
                lcd.backlight()
    except:
        with open("backlight", "w") as f:
            f.write("True")
    lcd.clear()
    if bad_pass == True:
        lcd.print(chr(5) + "    00:00   " + chr(2) + chr(1) + chr(3))
    else:
        lcd.print("     00:00   " + chr(2) + chr(1) + chr(3))
    wait()
    lcd.clear()
    lcd.print(chr(5) + "    00:00   " + chr(2) + chr(1) + chr(3))
    wait()
    open_my_safe()
def startscreen():
    global webrepl_status
    lcd.clear()
            
    try:
        with open("backlight", "r") as f:
            backlight_state = f.read()
            if backlight_state == "False":
                lcd.no_backlight()
            else:
                lcd.backlight()
    except:
        with open("backlight", "w") as f:
            f.write("True")
    if webrepl_status == True:
        lcd.print(chr(5) + "    00:00   " + chr(2) + chr(1) + chr(4))
    else:
        lcd.print("     00:00   " + chr(2) + chr(1) + chr(4))
    wait()
    show_my_menu()
def show_my_menu():
    menu.switch_menu(1)
    menu_loop()
def menu_loop():
    while running:
        menu.update() # Biblioteka zajmuje się resztą
def setings():
    menu.switch_menu(2)
def programs():
    menu.switch_menu(3)
def screen_off():
    lcd.print("Press any key")
    wait()
    lcd.no_display()
    lcd.no_backlight()
    wait()
    screen_on()

def screen_on():
    lcd.display()
    lcd.backlight()
def dev_mode():
    os.remove("boot.py")
    copy_file("boot_dev.py", "boot.py")
    lcd.clear()
    lcd.print("Dev active")
    wait()
def stable_mode():
    os.remove("boot.py")
    copy_file("boot_stable.py", "boot.py")
    lcd.clear()
    lcd.print("Stable active")
    wait()
def dev_warring():
    lcd.print("Note: Dev mode disables this control panel and screen.")
    wait()
    menu.switch_menu(10)
def hard_brick():
    dev_mode()
    lcd.clear()
    lcd.no_display()
    lcd.no_backlight()
    machine.reset()
def webrepl_disable():
    global webrepl_status
    import webrepl
    webrepl.stop()
    lcd.clear()
    lcd.print("Webrepl disabled")
    wait()
    webrepl_status = False
def webrepl_enable():
    global webrepl_status
    import webrepl
    webrepl.start()
    lcd.clear()
    lcd.print("Webrepl enabled")
    wait()
    webrepl_status = True
def webrepl_info():
    lcd.clear()
    lcd.print("192.168.4.1:8266")
    lcd.set_cursor(0, 1)
    lcd.print("pass:webrepl")
    wait()
def disable_ap():
    import network
    ap = network.WLAN(network.AP_IF) 
    ap.active(False)
    lcd.create_char(1, no_network)
def enable_ap():
    ap_point.start()
    sleep(3)
    lcd.create_char(1, network_icon)
def files():
    try:
        menu.clean_menu(20)
    except:
        pass
    
    lista_plikow = os.listdir()
    for plik in lista_plikow:
        if plik == "bajki":
            pass
        elif plik == "backlight":
            pass
        elif plik == "boot.py":
            pass
        elif plik == "boot_stable.py":
            pass
        elif plik == "boot_dev.py":
            pass
        elif plik == "boot_stable_nopass.py":
            pass
        elif plik == "connect.py":
            pass
        elif plik == "lock.py":
            pass
        elif plik == "menu.py":
            pass
        elif plik == "rozmenu.mpy":
            pass
        elif plik == "webrepl_cfg.py":
            pass
        elif plik == "ap_point.py":
            pass
        elif plik == "lib":
            pass
        
        else:
        # Używamy lambda p=plik, aby poprawnie przypisać nazwę pliku do każdej opcji
            menu.add_option(20, plik, lambda p=plik: runfile(p, "Options"))
    
    menu.add_option(20, "Back", lambda: menu.switch_menu(3))
    menu.switch_menu(20)

def runfile(filename, mode="True"):
    lcd.clear()
    
    if mode == "True":
        lcd.print("Running...")
        if filename.endswith(".py"):
            try:
                with open(filename, "r") as f:
                    script = f.read()
                lcd.clear()
                exec(script)
            except Exception as e:
                lcd.clear()
                lcd.print("Runtime Error")
                print("Error:", e)
            wait()
            startscreen()
        else:
            lcd.print("Not a .py file")
            wait()
            files()
    elif mode == "View":
        menu.clean_menu(20)
        with open(filename, "r") as f:
            lines = f.readlines()
            for line in lines:
                clean_line = line.strip()
                menu.add_option(20, clean_line, lambda: runfile(filename, "Options"))
            pass
        menu.switch_menu(20)

        
    elif mode == "Options":
        # To menu pokazuje się po kliknięciu w plik na liście
        try:
            menu.clean_menu(20)
        except:
            pass
        menu.add_option(20, "Run", lambda: runfile(filename, "True"))
        menu.add_option(20, "View", lambda: runfile(filename, "View"))
        menu.add_option(20, "Delete", lambda: os.remove(filename))
        menu.add_option(20, "Back", files)
        menu.switch_menu(20)

def disable_pass():
    os.remove("boot.py")
    copy_file("boot_stable_nopass.py", "boot.py")
    lcd.clear()
    lcd.print("Password deleted")
    wait()
def welcome_screen():
    sleep(1)
    beep(2000, 0.1)
    with open("boot.py", "r") as f:
        line = f.readline(1)
        print(line)
        if line == "#":
            print("Frist run")
            lcd.clear()
            lcd.print("Accept license!")
            lcd.set_cursor(0 , 1)
            lcd.print("Go to setings!")
            wait()
            lcd.clear()
            
    try:
        with open("backlight", "r") as f:
            backlight_state = f.read()
            if backlight_state == "False":
                lcd.no_backlight()
            else:
                lcd.backlight()
    except:
        with open("backlight", "w") as f:
            f.write("True")
    if reset == True:
        lcd.clear()
        beep(2000, 0.2)
        sleep(0.1)
        beep(2000, 0.2)
        sleep(0.1)
        beep(2000, 0.2)
        sleep(0.1)
        beep(2000, 0.2)
        sleep(0.1)
        beep(2000, 0.2)
        sleep(0.1)
        beep(2000, 0.2)
        sleep(0.1)
        beep(2000, 0.2)
        sleep(0.1)
        beep(2000, 0.2)
        sleep(0.1)
        beep(2000, 0.2)
        sleep(0.1)
        lcd.print("Reset mode")
        lcd.set_cursor(0, 1)
        lcd.print("Eject jumper")
        wait()
        lcd.clear()
        lcd.print("To safe data")
        lcd.set_cursor(0, 1)
        lcd.print("and reboot")
        wait()
        for i in range(10, -1, -1):
            lcd.clear()
            lcd.print("Press key(" + str(i) + ")")
            lcd.set_cursor(0, 1)
            lcd.print("To cancel reboot")
            wait()
        files = os.listdir()
        for i in files:
            if i == "ap_point.py":
                pass
            elif i == "boot.py":
                pass
            elif i == "boot_dev.py":
                pass
            elif i == "boot_stable.py":
                pass
            elif i == "boot_stable_nopass.py":
                pass
            elif i == "connect.py":
                pass
            elif i == "input_lcd.py":
                pass
            elif i == "lock.py":
                pass
            elif i == "menu.py":
                pass
            elif i == "rozmenu.mpy":
                pass
            elif i == "webrepl_cfg.py":
                pass
            elif i == "lib":
                pass
            elif i == "lib/":
                pass
            else:
                lcd.clear()
                lcd.print("Removing:")
                lcd.set_cursor(0, 1)
                sleep(0.5)
                os.remove(i)
        lcd.clear()
        lcd.print("Done! eject jumper")
        lcd.set_cursor(0, 1)
        lcd.print("and reboot")
        while True:
            pass
    lcd.clear()
    lcd.print("Welcome RozOS")
    lcd.set_cursor(0, 1)
    lcd.print("[")
    lcd.set_cursor(15, 1)
    lcd.print("]")
    for i in range(16):
        if i > 0 and i < 15:
            lcd.set_cursor(i, 1)
            lcd.print(chr(6))
            sleep(0.2)
        else:
            pass
def ram_info():
    lcd.clear()
    gc.collect()
    wolne_kb = gc.mem_free() // 1024
    lcd.print("Free RAM:")
    lcd.set_cursor(0, 1)
    lcd.print(str(wolne_kb) + " KB")
    
    wait()
def backlight(enabled):
    if enabled == True:
        try:
            os.remove("backlight")
        except:
            pass
        with open("backlight", "w") as f:
            f.write("True")
    else:
        try:
            os.remove("backlight")
        except:
            pass
        with open("backlight", "w") as f:
            f.write("False")
         
         
def system_select(system=" "):
    if system == "system.py":
        dev_mode()
        with open("boot.py", "a") as f:
            f.write("import system" + "\n")
            pass
        lcd.clear()
        lcd.print("System changed")
        wait()
    elif system == "RozOS":
        stable_mode()
        lcd.clear()
        lcd.print("System changed")
        wait()
    else:
        menu.clean_menu(20)
        menu.add_option(20, "RozOS", lambda: system_select("RozOS"))
        menu.add_option(20, "system.py mode", lambda: system_select("system.py"))
        menu.add_option(20, "Back", menu.switch_menu, 8)
        menu.switch_menu(20)
#############################################################  OPTIONAL PROGRAMS #######################################
def stan():
    lcd.clear()
    try:
        with open("bajki", "r") as f:
            bajki_stan = f.read()
            bajki_stan_clean = bajki_stan.strip()
            if bajki_stan_clean == "Ma":
                lcd.print("Ma bajki")
            else:
                lcd.print("Niema bajek")
    except:
        lcd.print("Brak ststusu")
    wait()
def niema():
    lcd.clear()
    try:
        os.remove("bajki")
    except:
        pass
    try:
        with open("bajki", "w") as f:
            f.write("Niema")
    except:
        lcd.print("Error")
    lcd.print("Zapisano!")
    wait()
def ma():
    lcd.clear()
    try:
        os.remove("bajki")
    except:
        pass
    try:
        with open("bajki", "w") as f:
            f.write("Ma")
    except:
        lcd.print("Error")
    lcd.print("Zapisano!")
    wait()

def first():
    with open('boot.py', 'r') as f:
        line1 = f.readline(1)
        if line1 == "#":
            return True
        else:
            return False
    
############################################################################ END OPTIONAL PROGRAMS ##################################
# 3. Inicjalizacja menu
menu = MenuManager(lcd, rot, przycisk, wrap=False)
menu.add_option(1, "Setings", setings)
menu.add_option(1, "Programs", programs)
menu.add_option(1, "Lock screen", lc_1)
menu.add_option(1, "Back", startscreen)

menu.add_option(2, "System control", menu.switch_menu, 8)
menu.add_option(2, "Network Control", menu.switch_menu, 15)
menu.add_option(2, "Screen Control", menu.switch_menu, 4)
menu.add_option(2, "User settings", menu.switch_menu, 18)
menu.add_option(2, "Back", show_my_menu)

menu.add_option(3, "Serial monitor", sm)
menu.add_option(3, "Info", sys_info)
menu.add_option(3, "Files", files)
################################################## OPTIONAL
menu.add_option(3, "Bajki", menu.switch_menu, 23)
################################################## OPTIONAL END
menu.add_option(3, "Back", show_my_menu)

menu.add_option(4, "Backlight", menu.switch_menu, 22)
menu.add_option(4, "Cursor", menu.switch_menu, 6)
menu.add_option(4, "Display", menu.switch_menu, 7)
menu.add_option(4, "Back", menu.switch_menu, 2)

menu.add_option(5, "Off", lcd.no_backlight)
menu.add_option(5, "On", lcd.backlight)
menu.add_option(5, "Back", menu.switch_menu, 4)

menu.add_option(6, "Off", lcd.no_cursor)
menu.add_option(6, "On", lcd.cursor)
menu.add_option(6, "Back", menu.switch_menu, 4)

menu.add_option(7, "Off", screen_off)
menu.add_option(7, "Back", menu.switch_menu, 4)

menu.add_option(8, "Flash option", menu.switch_menu, 19)
menu.add_option(8, "Mode control", menu.switch_menu, 9)
menu.add_option(8, "Power Control", menu.switch_menu, 11)
menu.add_option(8, "Hard brick", menu.switch_menu, 12)
menu.add_option(8, "Free RAM", ram_info)
menu.add_option(8, "Clean RAM", gc.collect)
menu.add_option(8, "Select system", system_select)
menu.add_option(8, "License", menu.switch_menu, 24)
menu.add_option(8, "Back", menu.switch_menu, 2)

menu.add_option(9, "Stable mode", stable_mode)
menu.add_option(9, "Dev mode", dev_warring)
menu.add_option(9, "Back", menu.switch_menu, 8)

menu.add_option(10, "Enable Dev mode", dev_mode)
menu.add_option(10, "Back", menu.switch_menu, 9)

menu.add_option(11, "Reboot", machine.reset)
menu.add_option(11, "Sleep", deep_sleep_mode)
menu.add_option(11, "Back", menu.switch_menu, 8)

menu.add_option(12, "Yes", hard_brick)
menu.add_option(12, "No", menu.switch_menu, 8)

menu.add_option(13, "Unlock", startscreen)
menu.add_option(13, "Lock", open_my_safe)

menu.add_option(14, "Unlock", menu.switch_menu, 1)
menu.add_option(14, "Lock", open_my_safe_1)

menu.add_option(15, "Webrepl", menu.switch_menu, 16)
menu.add_option(15, "Disable AP", disable_ap)
menu.add_option(15, "Enable AP", enable_ap)
menu.add_option(15, "Back", menu.switch_menu, 2)

menu.add_option(16, "Enable", webrepl_enable)
menu.add_option(16, "Disable", webrepl_disable)
menu.add_option(16, "Info", webrepl_info)
menu.add_option(16, "Back", menu.switch_menu, 15)

menu.add_option(17, "Enable", stable_mode)
menu.add_option(17, "Disable", disable_pass)
menu.add_option(17, "Back", menu.switch_menu, 18)

menu.add_option(18, "Password", menu.switch_menu, 17)
menu.add_option(18, "Backlight", menu.switch_menu, 21)
menu.add_option(18, "Back", menu.switch_menu, 2)

menu.add_option(19, "Enable Flash", exitp)
menu.add_option(19, "Enable serial", seriale)
menu.add_option(19, "Back", menu.switch_menu, 8)

menu.add_option(21, "On", backlight, True)
menu.add_option(21, "Off", backlight, False)
menu.add_option(21, "Back", menu.switch_menu, 18)

menu.add_option(22, "On", backlight, True)
menu.add_option(22, "Off", backlight, False)
menu.add_option(22, "Back", menu.switch_menu, 4)

if first() == True:
    menu.add_toggle(24, " Accept", False, lambda s: stable_mode())
else:
    menu.add_label(24, "Accepted")
menu.add_option(24, "Exit", startscreen)

################################################## OPTIONAL
menu.add_option(23, "Stan bajek", stan)
menu.add_option(23, "Dziecko niema", niema)
menu.add_option(23, "Dziecko ma", ma)
menu.add_option(23, "Exit", startscreen)
################################################## OPTIONAL END
# 4. Start
lcd.begin()
lcd.clear()
lcd.create_char(2, batteryi)
lcd.create_char(1, network_icon)
lcd.create_char(3, padlock_closed)
lcd.create_char(4, unlock)
lcd.create_char(5, enter_code)
lcd.create_char(6, pixel)

#open_my_safe() # Locked mode
def start_program(rp,):
    welcome_screen()#
    if rp == True:
        lc_1()
    else:
        startscreen() # Unlocked mode
#menu.show()



