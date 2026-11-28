# -*- coding: utf-8 -*-
# ЭТО КЛИЕНТ (Запускай в Python Coding, Pydroid 3 или на ПК)
import sys
import socket
import threading
import platform
import os

running = True

def receive_loop(sock):
    global running
    while running:
        try:
            data = sock.recv(4096)
            if not data:
                print("\n[Сервер закрыл соединение]")
                running = False
                break
            msg = data.decode("utf-8", "ignore")
            print(msg, end="", flush=True)
        except Exception:
            running = False
            break

def show_help():
    print("\n--- ЛОКАЛЬНЫЕ КОМАНДЫ ---")
    print(" /help    - эта справка")
    print(" /admin   - справка по админке")
    print(" /ava X   - сменить аву на 'X'")
    print(" /who     - кто в чате")
    print(" /quit    - выйти")
    print("\n(Все команды с ! отправляются на сервер)")

def show_admin_help():
    print("\n--- АДМИНКА (отправляется на сервер) ---")
    print(" !help    - справка сервера")
    print(" !users   - кто онлайн")
    print(" !json    - показать базу аккаунтов")
    print(" !kick X  - выгнать юзера X")
    print(" !ban X   - забанить по IP")
    print(" !bc X    - объявление всем")

def main():
    global running
    
    # Проверяем, запущен ли клиент на ПК или на телефоне
    is_android = 'ANDROID_STORAGE' in os.environ or (platform.system() == 'Linux' and 'com.termux' in os.environ.get('PREFIX', ''))
    
    if is_android:
        # Если запущен на телефоне - стучимся на IP твоего ПК
        host = "192.168.31.21" 
        print("[*] Обнаружен Android. Подключаемся по Wi-Fi к ПК.")
    else:
        # Если на ПК - стучимся на локалхост (сам себя)
        host = "127.0.0.1"     
        print("[*] Обнаружен ПК. Подключаемся через localhost.")
        
    port = 9999

    print("=== Подключение к {}:{} ===".format(host, port))
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.connect((host, port))
    except Exception as e:
        print("Ошибка подключения:", e)
        print("Проверь: запущен ли сервер? Верный ли IP? В одной ли вы сети?")
        return

    # 1. Ждем запрос пароля от сервера
    try:
        req = sock.recv(1024).decode("utf-8", "ignore")
        print(req, end="", flush=True) 
    except:
        pass

    # Вводим общий пароль сервера (13579)
    try:
        srv_pwd = input()
        sock.sendall((srv_pwd + "\n").encode("utf-8"))
    except (EOFError, KeyboardInterrupt):
        print("\nВвод прерван.")
        sock.close()
        return

    # 2. Ждем ответ на пароль
    try:
        resp = sock.recv(1024).decode("utf-8", "ignore")
        print(resp, end="")
        if "Неверный пароль" in resp:
            sock.close()
            return
    except:
        return

    # 3. Запускаем фоновый поток для чтения чата
    threading.Thread(target=receive_loop, args=(sock,), daemon=True).start()

    while running:
        try:
            msg = input("> ")
            if not msg:
                continue
            
            # --- ЛОКАЛЬНЫЕ КОМАНДЫ КЛИЕНТА ---
            if msg.strip().lower() == "/help":
                show_help()
                continue
            elif msg.strip().lower() == "/admin":
                show_admin_help()
                continue
            
            # --- ВСЁ ОСТАЛЬНОЕ НА СЕРВЕР ---
            sock.sendall((msg + "\n").encode("utf-8"))
            
        except (EOFError, KeyboardInterrupt):
            continue
        except Exception:
            break

    sock.close()
    print("\nВыход.")

if __name__ == "__main__":
    main()