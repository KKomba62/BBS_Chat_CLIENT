# -*- coding: utf-8 -*-
# ЭТО КЛИЕНТ (Запускай в Python Coding, Pydroid 3 или на ПК)
import sys
import socket
import threading
import platform
import os

running = True

def discover_server():
    """Слушает UDP-порт, чтобы найти сервер в сети."""
    print("[*] Сканирую Wi-Fi на наличие сервера...")
    udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    udp_sock.bind(("", 9998))
    udp_sock.settimeout(3.0) # Ждем 3 секунды
    try:
        while True:
            data, addr = udp_sock.recvfrom(1024)
            if data == b"BBS_SERVER_HERE":
                udp_sock.close()
                print("[+] Сервер найден по IP: {}".format(addr[0]))
                return addr[0]
    except socket.timeout:
        print("[-] Авто-поиск не удался (роутер блокирует?).")
    except Exception as e:
        print("[-] Ошибка авто-поиска: {}".format(e))
    finally:
        udp_sock.close()
    return None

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
    print(" /help /admin /nick /ava /who /quit")
    print(" /reg <логин> <пароль> <пароль> [ник]")

def show_admin_help():
    print("\n--- АДМИНКА ---")
    print(" !help !users !json !kick !ban !bc !setnick !setava")

def main():
    global running
    
    # МАГИЯ ПОИСКА
    host = discover_server()
    
    # Если сервер не крикнул, пробуем локалхост (вдруг он на этом же устройстве)
    if not host:
        host = "127.0.0.1"
        print("[*] Пробуем стандартный localhost (127.0.0.1)...")
        
    port = 9999

    print("=== Подключение к {}:{} ===".format(host, port))
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        # Пытаемся подключиться
        sock.connect((host, port))
    except Exception as e:
        print("[-] Не удалось подключиться к {}: {}".format(host, e))
        
        # Если локалхост мертв, просим IP вручную
        print("\n[!] Авто-подключение провалилось.")
        host = input("Введи IP сервера вручную (например, 192.168.31.21): ").strip()
        if not host:
            return
            
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            print("=== Подключение к {}:{} ===".format(host, port))
            sock.connect((host, port))
        except Exception as e2:
            print("[-] Опять ошибка: {}".format(e2))
            return

    try:
        req = sock.recv(1024).decode("utf-8", "ignore")
        print(req, end="", flush=True) 
    except:
        pass

    try:
        srv_pwd = input()
        sock.sendall((srv_pwd + "\n").encode("utf-8"))
    except (EOFError, KeyboardInterrupt):
        print("\nВвод прерван.")
        sock.close()
        return

    try:
        resp = sock.recv(1024).decode("utf-8", "ignore")
        print(resp, end="")
        if "Неверный пароль" in resp:
            sock.close()
            return
    except:
        return

    threading.Thread(target=receive_loop, args=(sock,), daemon=True).start()

    while running:
        try:
            msg = input("> ")
            if not msg:
                continue
            
            if msg.strip().lower() == "/help":
                show_help()
                continue
            elif msg.strip().lower() == "/admin":
                show_admin_help()
                continue
            
            sock.sendall((msg + "\n").encode("utf-8"))
            
        except (EOFError, KeyboardInterrupt):
            continue
        except Exception:
            break

    sock.close()
    print("\nВыход.")

if __name__ == "__main__":
    main()