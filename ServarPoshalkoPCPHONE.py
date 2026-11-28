# -*- coding: utf-8 -*-
# ЭТО СЕРВАК (Запускай на ПК или в Pydroid 3)
import socket
import threading
import datetime
import json
import os
import re
import platform
import time

HOST = "0.0.0.0"
PORT = 9999
UDP_PORT = 9998  # Порт для авто-поиска
SERVER_PASSWORD = "13579"
clients = []
lock = threading.Lock()
ADMIN_LOGINS = ["admin", "Komba62"]
banned_ips = set()

# --- АНТИ-ФЛУД ---
IP_CONNECTIONS = {} 
IP_MESSAGE_TIMES = {} 
MAX_MSG_PER_SEC = 5
MAX_CONN_PER_IP = 3

# --- ПАПКА ДЛЯ БАЗЫ ---
if platform.system() == "Windows":
    APP_DATA = os.getenv('APPDATA')
    BASE_DIR = os.path.join(APP_DATA, "ServerBase")
else:
    BASE_DIR = os.path.join(os.path.expanduser("~"), ".serverbase")

os.makedirs(BASE_DIR, exist_ok=True)
USERS_FILE = os.path.join(BASE_DIR, "users.json")

BANNER = r"""
╔══════════════════════════════════════════════════════╗
║  ██████╗ ██████╗ ███████╗     ██████╗██╗  ██╗ █████╗ ║
║  ██╔══██╗██╔══██╗██╔════╝    ██╔════╝██║  ██║██╔══██╗║
║  ██████╔╝██████╔╝███████╗    ██║     ███████║███████║║
║  ██╔══██╗██╔══██╗╚════██║    ██║     ██╔══██║██╔══██║║
║  ██████╔╝██████╔╝███████║    ╚██████╗██║  ██║██║  ██║║
║  ╚═════╝ ╚═════╝ ╚══════╝     ╚═════╝╚═╝  ╚═╝╚═╝  ╚═╝║
║              [ BBS-CHAT v6.0 / 1994 ]                ║
╚══════════════════════════════════════════════════════╝
"""

NYAN_HTTP = """HTTP/1.1 200 OK\r
Content-Type: text/html; charset=utf-8\r
Connection: close\r
\r
<!DOCTYPE html>
<html>
<head><title>Нян-кот</title></head>
<body style="background-color: black; color: #00ff00; font-family: monospace; text-align: center; padding-top: 50px;">
    <pre>
      /\\_/\\
     ( o.o )
      > ^ <
   ~ meow ~
    </pre>
    <h1>Слыш, блять. Куда лезешь, любопытный дохера.</h1>
    <p>Это BBS-чат, а не сайт. Вали отсюда!</p>
</body>
</html>
"""

# --- МАГИЯ АВТО-ПОИСКА (BROADCAST) ---
def udp_broadcast():
    udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    while True:
        try:
            # Кричим на всю локальную сеть
            udp_sock.sendto(b"BBS_SERVER_HERE", ("<broadcast>", UDP_PORT))
        except:
            pass
        time.sleep(2)

def load_users():
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_users(users):
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=4)

users_db = load_users()

def ts():
    return datetime.datetime.now().strftime("%H:%M:%S")

def broadcast(msg, exclude=None):
    with lock:
        dead_clients = []
        for sock, login, d_name, ava, ip in clients[:]:
            if sock is exclude: continue
            try: 
                sock.sendall(msg.encode("utf-8"))
            except Exception:
                dead_clients.append((sock, login, d_name, ava, ip))
        
        for dead in dead_clients:
            try: dead[0].close()
            except: pass
            if dead in clients: clients.remove(dead)

def get_client_by_login(login):
    with lock:
        for c in clients:
            if c[1].lower() == login.lower():
                return c
    return None

def kick_user(sock, login, reason="кикнут"):
    try:
        sock.sendall(("\r\n[!] Вы были " + reason + "\r\n").encode("utf-8"))
        sock.close()
    except: pass
    with lock:
        clients[:] = [c for c in clients if c[0] is not sock]
    broadcast("\r\n*** " + login + " " + reason + " ***\r\n")

def check_flood(ip):
    now = time.time()
    if ip not in IP_MESSAGE_TIMES:
        IP_MESSAGE_TIMES[ip] = []
    IP_MESSAGE_TIMES[ip] = [t for t in IP_MESSAGE_TIMES[ip] if now - t < 1.0]
    if len(IP_MESSAGE_TIMES[ip]) >= MAX_MSG_PER_SEC:
        return False 
    IP_MESSAGE_TIMES[ip].append(now)
    return True

def console_input():
    while True:
        try:
            cmd = input()
            if not cmd: continue
            parts = cmd.strip().split(" ", 1)
            action = parts[0].lower()
            arg = parts[1] if len(parts) > 1 else ""

            if action in ("!adm", "!help"):
                print("\n--- КОНСОЛЬНЫЕ КОМАНДЫ ---")
                print(" !users !json !kick <логин> !ban <логин> !bc <текст>")
                print(" !setnick <логин> <ник> !setava <логин> <ава>")
            elif action == "!users":
                with lock:
                    print("\nОнлайн: " + ", ".join("{} ({}) [{}]".format(c[2], c[1], c[4]) for c in clients))
            elif action == "!json":
                print("\nБаза ({}):".format(USERS_FILE))
                print(json.dumps(users_db, ensure_ascii=False, indent=2))
            elif action == "!kick":
                c = get_client_by_login(arg)
                if c: kick_user(c[0], c[2], "выгнан с консоли"); print("Кикнут: " + c[2])
                else: print("Не найден")
            elif action == "!ban":
                c = get_client_by_login(arg)
                if c: 
                    banned_ips.add(c[4])
                    kick_user(c[0], c[2], "ЗАБАНЕН")
                    print("Забанен: " + c[4])
                else: print("Не найден")
            elif action == "!bc":
                broadcast("\r\n[ОБЪЯВЛЕНИЕ] " + arg + "\r\n")
                print("Отправлено.")
            elif action == "!setnick":
                sparts = arg.split(" ", 1)
                if len(sparts) == 2:
                    target_login, new_nick = sparts[0], sparts[1]
                    found = None
                    for u in users_db:
                        if u.lower() == target_login.lower():
                            found = u; break
                    if found:
                        users_db[found]["name"] = new_nick
                        save_users(users_db)
                        c = get_client_by_login(found)
                        if c:
                            with lock:
                                for i, cl in enumerate(clients):
                                    if cl[1] == found:
                                        clients[i] = (cl[0], cl[1], new_nick, cl[3], cl[4])
                                        break
                            broadcast("\r\n*** {} теперь известен как {} ***\r\n".format(found, new_nick))
                        print("Ник изменен.")
                    else: print("Логин не найден")
                else: print("Формат: !setnick логин ник")
            elif action == "!setava":
                sparts = arg.split(" ", 1)
                if len(sparts) == 2:
                    target_login, new_ava = sparts[0], sparts[1]
                    found = None
                    for u in users_db:
                        if u.lower() == target_login.lower():
                            found = u; break
                    if found:
                        users_db[found]["avatar"] = new_ava
                        save_users(users_db)
                        c = get_client_by_login(found)
                        if c:
                            with lock:
                                for i, cl in enumerate(clients):
                                    if cl[1] == found:
                                        clients[i] = (cl[0], cl[1], cl[2], new_ava, cl[4])
                                        break
                        print("Ава изменена.")
                    else: print("Логин не найден")
                else: print("Формат: !setava логин ава")
            else:
                print("Неизвестная команда. Введи !adm.")
        except:
            pass

def handle_client(conn, addr):
    login = None
    d_name = None
    avatar = "👤"
    ip = addr[0]
    
    if ip in banned_ips:
        conn.sendall("Вы забанены.\r\n".encode("utf-8"))
        conn.close()
        return
    
    with lock:
        if ip not in IP_CONNECTIONS:
            IP_CONNECTIONS[ip] = 0
        IP_CONNECTIONS[ip] += 1
        if IP_CONNECTIONS[ip] > MAX_CONN_PER_IP:
            conn.sendall("[-] Слишком много подключений с вашего IP.\r\n".encode("utf-8"))
            conn.close()
            IP_CONNECTIONS[ip] -= 1
            return

    conn.settimeout(None)
    
    try:
        conn.settimeout(2.0)
        try:
            first_packet = conn.recv(1024).decode("utf-8", "ignore")
        except socket.timeout:
            first_packet = ""
        conn.settimeout(None)

        if first_packet.startswith("GET ") or first_packet.startswith("POST ") or "HTTP" in first_packet:
            conn.sendall(NYAN_HTTP.encode("utf-8"))
            conn.close()
            print("\n[?] {} залез через браузер. Отправлен нян-кот.".format(ip))
            return
        
        if first_packet and not first_packet.startswith("HTTP"):
            srv_pwd = first_packet.strip()
        else:
            conn.sendall("Введите пароль для входа на сервер: ".encode("utf-8"))
            srv_pwd = conn.recv(1024).decode("utf-8", "ignore").strip()

        if srv_pwd != SERVER_PASSWORD:
            conn.sendall("[!] Неверный пароль.\r\n".encode("utf-8"))
            conn.close()
            return
            
        conn.sendall(BANNER.encode("utf-8"))
        conn.sendall("\n========================================================\n"
                     "/reg <Логин> <Пароль> <Пароль> <Ник>\n"
                     "/login <Логин> <Пароль>\n"
                     "========================================================\n".encode("utf-8"))
        
        authed = False
        while not authed:
            conn.sendall("> ".encode("utf-8"))
            raw_data = conn.recv(1024).decode("utf-8", "ignore").strip()
            if not raw_data: return
            
            raw_data = re.sub(r'\s+', ' ', raw_data)
            parts = raw_data.split(" ")
            cmd = parts[0].lower()
            
            if cmd == "/reg":
                if len(parts) < 4:
                    conn.sendall("[-] Формат: /reg Логин Пароль Пароль [Ник]\r\n".encode("utf-8"))
                    continue
                
                reg_login = parts[1].strip('" ')
                pwd1 = parts[2].strip('" ')
                pwd2 = parts[3].strip('" ')
                reg_name = parts[4].strip('" ') if len(parts) > 4 else reg_login
                
                if pwd1 != pwd2:
                    conn.sendall("[-] Пароли не совпадают!\r\n".encode("utf-8"))
                    continue
                
                if reg_login.lower() in [u.lower() for u in users_db]:
                    conn.sendall("[-] Этот логин уже занят!\r\n".encode("utf-8"))
                    continue
                
                users_db[reg_login] = {"password": pwd1, "name": reg_name, "avatar": "👤"}
                save_users(users_db)
                conn.sendall("[+] Аккаунт создан! Войдите (/login).\r\n".encode("utf-8"))
                print("\n[{}] Зарегистрирован: {} (Ник: {})".format(ts(), reg_login, reg_name))
                
            elif cmd == "/login":
                if len(parts) < 3:
                    conn.sendall("[-] Формат: /login Логин Пароль\r\n".encode("utf-8"))
                    continue
                
                log_login = parts[1].strip('" ')
                pwd = parts[2].strip('" ')
                
                found_login = None
                for u in users_db:
                    if u.lower() == log_login.lower():
                        found_login = u
                        break
                
                if not found_login:
                    conn.sendall("[-] Пользователь не найден.\r\n".encode("utf-8"))
                    continue
                    
                if users_db[found_login]["password"] != pwd:
                    conn.sendall("[-] Неверный пароль!\r\n".encode("utf-8"))
                    continue
                
                login = found_login
                d_name = users_db[login].get("name", login)
                avatar = users_db[login].get("avatar", "👤")
                authed = True
                print("\n[{}] + {} ({}) вошел".format(ts(), d_name, login))
            else:
                conn.sendall("[-] Неизвестная команда.\r\n".encode("utf-8"))

        with lock:
            clients.append((conn, login, d_name, avatar, ip))
            
        broadcast("\r\n*** {} вошёл в чат ***\r\n".format(d_name), exclude=conn)
        conn.sendall(("\r\n[+] Добро пожаловать, {}!\r\n".format(d_name)).encode("utf-8"))

        while True:
            data = conn.recv(4096)
            if not data: break
            text = data.decode("utf-8", "ignore").strip()
            if not text: continue

            if not check_flood(ip):
                kick_user(conn, d_name, "кикнут за флуд")
                break

            if len(text) > 500:
                conn.sendall("[-] Слишком длинное сообщение.\r\n".encode("utf-8"))
                continue

            if text.startswith("!") or text.startswith("/"):
                parts = text.split(" ", 1)
                cmd = parts[0].lower()
                arg = parts[1].strip() if len(parts) > 1 else ""

                if cmd == "/quit":
                    break
                elif cmd == "/who":
                    with lock:
                        names = ", ".join("{}[{}]".format(c[3], c[2]) for c in clients)
                    conn.sendall(("[+] В чате ({}): {}\r\n".format(len(clients), names)).encode("utf-8"))
                    continue
                elif cmd == "/nick":
                    if arg:
                        users_db[login]["name"] = arg
                        save_users(users_db)
                        d_name = arg
                        with lock:
                            for i, c in enumerate(clients):
                                if c[0] is conn:
                                    clients[i] = (c[0], c[1], d_name, c[3], c[4])
                                    break
                        conn.sendall(("[+] Ник изменен на: {}\r\n".format(arg)).encode("utf-8"))
                        broadcast("\r\n*** {} теперь известен как {} ***\r\n".format(login, arg))
                    else:
                        conn.sendall("[-] Формат: /nick НовыйНик\r\n".encode("utf-8"))
                    continue
                elif cmd == "/ava":
                    if arg:
                        users_db[login]["avatar"] = arg
                        save_users(users_db)
                        avatar = arg
                        with lock:
                            for i, c in enumerate(clients):
                                if c[0] is conn:
                                    clients[i] = (c[0], c[1], c[2], avatar, c[4])
                                    break
                        conn.sendall(("[+] Ава изменена на: {}\r\n".format(arg)).encode("utf-8"))
                    else:
                        conn.sendall("[-] Формат: /ava твой_текст\r\n".encode("utf-8"))
                    continue
                
                if login in ADMIN_LOGINS:
                    if cmd == "!help":
                        conn.sendall("\n--- АДМИН-КОМАНДЫ ---\r\n"
                                     "!users !json !kick <логин> !ban <логин> !bc <текст>\r\n"
                                     "!setnick <логин> <ник> !setava <логин> <ава>\r\n".encode("utf-8"))
                    elif cmd == "!users":
                        with lock:
                            names = "\r\n".join("[{}] {} ({})".format(c[3], c[2], c[1]) for c in clients)
                        conn.sendall(("[+] Онлайн:\r\n" + names + "\r\n").encode("utf-8"))
                    elif cmd == "!json":
                        conn.sendall(("\n" + json.dumps(users_db, ensure_ascii=False, indent=2) + "\r\n").encode("utf-8"))
                    elif cmd == "!kick":
                        c = get_client_by_login(arg)
                        if c: kick_user(c[0], c[2], "выгнан админом"); conn.sendall("[+] Кикнут\r\n".encode("utf-8"))
                        else: conn.sendall("[-] Не найден\r\n".encode("utf-8"))
                    elif cmd == "!ban":
                        c = get_client_by_login(arg)
                        if c: 
                            banned_ips.add(c[4])
                            kick_user(c[0], c[2], "ЗАБАНЕН")
                            conn.sendall("[+] Забанен\r\n".encode("utf-8"))
                        else: conn.sendall("[-] Не найден\r\n".encode("utf-8"))
                    elif cmd == "!bc":
                        broadcast("\r\n[ОБЪЯВЛЕНИЕ] " + arg + "\r\n")
                        conn.sendall("[+] Отправлено\r\n".encode("utf-8"))
                    elif cmd == "!setnick":
                        sparts = arg.split(" ", 1)
                        if len(sparts) == 2:
                            target_login, new_nick = sparts[0], sparts[1]
                            found = None
                            for u in users_db:
                                if u.lower() == target_login.lower():
                                    found = u; break
                            if found:
                                users_db[found]["name"] = new_nick
                                save_users(users_db)
                                c = get_client_by_login(found)
                                if c:
                                    with lock:
                                        for i, cl in enumerate(clients):
                                            if cl[1] == found:
                                                clients[i] = (cl[0], cl[1], new_nick, cl[3], cl[4])
                                                break
                                    broadcast("\r\n*** {} теперь известен как {} ***\r\n".format(found, new_nick))
                                conn.sendall("[+] Ник изменен\r\n".encode("utf-8"))
                            else: conn.sendall("[-] Логин не найден\r\n".encode("utf-8"))
                        else: conn.sendall("[-] Формат: !setnick логин ник\r\n".encode("utf-8"))
                    elif cmd == "!setava":
                        sparts = arg.split(" ", 1)
                        if len(sparts) == 2:
                            target_login, new_ava = sparts[0], sparts[1]
                            found = None
                            for u in users_db:
                                if u.lower() == target_login.lower():
                                    found = u; break
                            if found:
                                users_db[found]["avatar"] = new_ava
                                save_users(users_db)
                                c = get_client_by_login(found)
                                if c:
                                    with lock:
                                        for i, cl in enumerate(clients):
                                            if cl[1] == found:
                                                clients[i] = (cl[0], cl[1], cl[2], new_ava, cl[4])
                                                break
                                conn.sendall("[+] Ава изменена\r\n".encode("utf-8"))
                            else: conn.sendall("[-] Логин не найден\r\n".encode("utf-8"))
                        else: conn.sendall("[-] Формат: !setava логин ава\r\n".encode("utf-8"))
                    else:
                        conn.sendall("[-] Неизвестная админ-команда. Введи !help\r\n".encode("utf-8"))
                    continue

                conn.sendall("[-] Неизвестная команда.\r\n".encode("utf-8"))
                continue

            line = "{} [{}] {}: {}\r\n".format(avatar, ts(), d_name, text)
            print(line, end="")
            broadcast(line, exclude=conn)

    except Exception as e:
        print("\n[-] Ошибка клиента {}: {}".format(ip, e))
    finally:
        with lock:
            clients[:] = [c for c in clients if c[0] is not conn]
            if ip in IP_CONNECTIONS:
                IP_CONNECTIONS[ip] -= 1
                if IP_CONNECTIONS[ip] <= 0:
                    del IP_CONNECTIONS[ip]
        try: conn.close()
        except: pass
        if login:
            print("[{}] - {} ({}) отключился".format(ts(), d_name, login))
            broadcast("\r\n*** {} покинул чат ***\r\n".format(d_name))

def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, PORT))
    srv.listen(16)
    
    print(BANNER)
    print("=== СЕРВЕР ЗАПУЩЕН ===")
    print("Слушаем TCP 0.0.0.0:{}".format(PORT))
    print("Включено авто-объявление в сети (UDP {}).".format(UDP_PORT))
    print("Папка с базой: {}".format(BASE_DIR))
    
    # Запускаем кричалку в сеть
    threading.Thread(target=udp_broadcast, daemon=True).start()
    threading.Thread(target=console_input, daemon=True).start()
    
    try:
        while True:
            conn, addr = srv.accept()
            threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()
    except KeyboardInterrupt:
        print("\nОстановка...")
        srv.close()

if __name__ == "__main__":
    main()