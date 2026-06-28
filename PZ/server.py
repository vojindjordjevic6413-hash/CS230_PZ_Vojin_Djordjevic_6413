import socket
import threading
import os
import time
import sys
from interceptor import log_action


class Server:
    def __init__(self, host='127.0.0.1', port=5555):
        self.host = host
        self.port = port
        self.sessions = {}
        self._init_files()

    def _init_files(self):
        if not os.path.exists('vehicles.txt'):
            with open('vehicles.txt', 'w') as f:
                f.write("Audi A4:True\nBMW X5:True\nGolf 6:False\nFiat 500:True\n")
        if not os.path.exists('users.txt'):
            with open('users.txt', 'w') as f:
                f.write("pera:123\nmika:123\n")
        if not os.path.exists('mailboxes'):
            os.makedirs('mailboxes')

    def load_vehicles(self):
        v = {}
        with open('vehicles.txt', 'r') as f:
            for line in f:
                if ':' in line:
                    name, avail = line.strip().split(':')
                    v[name] = avail == 'True'
        return v

    def save_vehicles(self, v):
        with open('vehicles.txt', 'w') as f:
            for name, avail in v.items():
                f.write(f"{name}:{avail}\n")

    def load_users(self):
        u = {}
        with open('users.txt', 'r') as f:
            for line in f:
                if ':' in line:
                    name, pwd = line.strip().split(':')
                    u[name] = pwd
        return u

    def add_to_mailbox(self, username, msg):
        with open(f'mailboxes/{username}.txt', 'a') as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg} | PROCITANO: ne\n")

    def _read_mailbox_file(self, username):
        path = f'mailboxes/{username}.txt'
        if not os.path.exists(path):
            return []
        with open(path, 'r') as f:
            return [line.strip() for line in f.readlines()]

    def _write_mailbox_file(self, username, lines):
        with open(f'mailboxes/{username}.txt', 'w') as f:
            for line in lines:
                f.write(line + '\n')

    @log_action
    def read_mailbox(self, username):
        lines = self._read_mailbox_file(username)
        if not lines:
            return "OK:Nema poruka u mailbox-u"
        return "OK:" + "|".join(lines)

    @log_action
    def read_unread(self, username):
        lines = self._read_mailbox_file(username)
        unread = [l for l in lines if "PROCITANO: ne" in l]
        if not unread:
            return "OK:Nema nepročitanih poruka"
        return "OK:" + "|".join(unread)

    @log_action
    def mark_as_read(self, username, index):
        lines = self._read_mailbox_file(username)
        if not lines:
            return "ERROR:Mailbox je prazan"
        try:
            idx = int(index) - 1
            if idx < 0 or idx >= len(lines):
                return "ERROR:Neispravan indeks poruke"
            lines[idx] = lines[idx].replace("PROCITANO: ne", "PROCITANO: da")
            self._write_mailbox_file(username, lines)
            return f"OK:Poruka {index} označena kao pročitana"
        except ValueError:
            return "ERROR:Indeks mora biti broj"

    @log_action
    def clear_mailbox(self, username):
        path = f'mailboxes/{username}.txt'
        if os.path.exists(path):
            os.remove(path)
            return "OK:Mailbox obrisan"
        return "OK:Mailbox je već prazan"

    @log_action
    def handle_login(self, username, password):
        users = self.load_users()
        if username not in users:
            return f"ERROR:Korisnik '{username}' ne postoji"
        if users[username] != password:
            return "ERROR:Pogrešna lozinka"
        token = f"{username}_{int(time.time())}"
        self.sessions[token] = username
        return f"OK:{token}"

    @log_action
    def handle_register(self, username, password):
        users = self.load_users()
        if username in users:
            return "ERROR:Korisnik već postoji"
        with open('users.txt', 'a') as f:
            f.write(f"{username}:{password}\n")
        return "OK:Registracija uspešna"

    @log_action
    def list_vehicles(self):
        v = self.load_vehicles()
        parts = [f"{name}:{'DOSTUPNO' if avail else 'IZNAJMLJENO'}" for name, avail in v.items()]
        return "OK:" + "|".join(parts)

    @log_action
    def check_vehicle(self, vehicle):
        v = self.load_vehicles()
        if vehicle not in v:
            return f"ERROR:Vozilo {vehicle} ne postoji"
        status = "DOSTUPNO" if v[vehicle] else "IZNAJMLJENO"
        return f"OK:{vehicle} je {status}"

    @log_action
    def rent(self, username, vehicle):
        v = self.load_vehicles()
        if vehicle not in v:
            return f"ERROR:Vozilo {vehicle} ne postoji"
        if not v[vehicle]:
            return f"ERROR:Vozilo {vehicle} je već iznajmljeno"
        v[vehicle] = False
        self.save_vehicles(v)
        msg = f"Vozilo {vehicle} je iznajmio/la {username}"
        for korisnik in self.load_users().keys():
            self.add_to_mailbox(korisnik, f"[IZNAJMLJENO] {msg}")
        return f"OK:Uspešno iznajmljen {vehicle}"

    @log_action
    def return_vehicle(self, username, vehicle):
        v = self.load_vehicles()
        if vehicle not in v:
            return f"ERROR:Vozilo {vehicle} ne postoji"
        if v[vehicle]:
            return f"ERROR:Vozilo {vehicle} nije iznajmljeno"
        v[vehicle] = True
        self.save_vehicles(v)
        msg = f"Vozilo {vehicle} je sada DOSTUPNO!"
        for korisnik in self.load_users().keys():
            self.add_to_mailbox(korisnik, f"[VRACENO] {msg}")
        return f"OK:Vraćen {vehicle}. Obaveštenje poslato svim korisnicima."

    @log_action
    def logout(self, token):
        if token in self.sessions:
            del self.sessions[token]
            return "OK:Odjavljeni ste"
        return "ERROR:Niste prijavljeni"

    @log_action
    def process(self, data, token):
        parts = data.split(':')
        cmd = parts[0].upper()

        if cmd == "LOGIN" and len(parts) >= 3:
            return self.handle_login(parts[1], parts[2])
        if cmd == "REGISTER" and len(parts) >= 3:
            return self.handle_register(parts[1], parts[2])

        if not token or token not in self.sessions:
            return "ERROR:Niste prijavljeni"
        username = self.sessions[token]

        if cmd == "LISTA":
            return self.list_vehicles()
        elif cmd == "PROVERI" and len(parts) >= 2:
            return self.check_vehicle(parts[1])
        elif cmd == "IZNAJMI" and len(parts) >= 2:
            return self.rent(username, parts[1])
        elif cmd == "VRATI" and len(parts) >= 2:
            return self.return_vehicle(username, parts[1])
        elif cmd == "MAILBOX":
            return self.read_mailbox(username)
        elif cmd == "UNREAD":
            return self.read_unread(username)
        elif cmd == "MARK_READ" and len(parts) >= 2:
            return self.mark_as_read(username, parts[1])
        elif cmd == "CLEAR":
            return self.clear_mailbox(username)
        elif cmd == "ODJAVA":
            return self.logout(token)

        return f"ERROR:Nepoznata komanda"

    @log_action
    def handle_client(self, sock, addr):
        print(f"Klijent: {addr}")
        token = None
        try:
            while True:
                data = sock.recv(1024).decode()
                if not data:
                    break
                resp = self.process(data, token)
                if data.startswith("LOGIN") and resp.startswith("OK:"):
                    token = resp[3:]
                if data.startswith("ODJAVA"):
                    token = None
                sock.send(resp.encode())
        except Exception as e:
            print(f"Greška: {e}")
        finally:
            sock.close()
            print(f"Klijent {addr} zatvoren")

    def start(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((self.host, self.port))
        s.listen(5)
        print(f"\nSERVER na {self.host}:{self.port}")
        while True:
            client, addr = s.accept()
            threading.Thread(target=self.handle_client, args=(client, addr), daemon=True).start()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5555
    server = Server(port=port)
    server.start()