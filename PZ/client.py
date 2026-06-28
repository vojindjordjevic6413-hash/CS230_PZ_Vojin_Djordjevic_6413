import socket
import time


class Client:
    def __init__(self, host='127.0.0.1', port=8081):
        self.host = host
        self.port = port
        self.sock = None
        self.token = None

    def connect(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.settimeout(0.5)
        self.sock.connect((self.host, self.port))
        print(f"Povezan na server {self.host}:{self.port}")

    def send(self, cmd, wait=True):
        self.sock.settimeout(0.5)
        self.sock.send(cmd.encode())
        if wait:
            return self.sock.recv(4096).decode()
        return None

    def login(self):
        user = input("Korisničko ime: ")
        pwd = input("Lozinka: ")
        resp = self.send(f"LOGIN:{user}:{pwd}")
        if resp and resp.startswith("OK:"):
            self.token = resp[3:]
            print("Prijava uspešna!")
            return True
        print(f"Greška: {resp[6:] if resp else 'Nema odgovora'}")
        return False

    def register(self):
        user = input("Novo korisničko ime: ")
        pwd = input("Lozinka: ")
        resp = self.send(f"REGISTER:{user}:{pwd}")
        if resp and resp.startswith("OK:"):
            print("Registracija uspešna!")
            return True
        print(f"Greška: {resp[6:] if resp else 'Nema odgovora'}")
        return False

    def send_auth(self, cmd):
        if not self.token:
            print("Niste prijavljeni!")
            return None
        return self.send(f"{cmd}:{self.token}")

    def menu(self):
        while True:
            print("\n" + "=" * 40)
            print("1. Lista vozila")
            print("2. Proveri vozilo")
            print("3. Iznajmi")
            print("4. Vrati")
            print("5. Mailbox")
            print("6. Nepročitane")
            print("7. Obriši mailbox")
            print("8. Označi kao pročitano")
            print("0. Odjava")
            print("=" * 40)

            ch = input("Izbor: ")

            if ch == '1':
                resp = self.send_auth("LISTA")
                if resp and resp.startswith("OK:"):
                    print("\nSVA VOZILA:")
                    for item in resp[3:].split('|'):
                        if ':' in item:
                            name, status = item.split(':')
                            print(f"   {name}: {status}")
                elif resp:
                    print(resp[6:])

            elif ch == '2':
                vehicle = input("Naziv vozila: ")
                resp = self.send(f"PROVERI:{vehicle}:{self.token}")
                if resp and resp.startswith("OK:"):
                    print(resp[3:])
                elif resp:
                    print(resp[6:])

            elif ch == '3':
                vehicle = input("Naziv vozila: ")
                resp = self.send(f"IZNAJMI:{vehicle}:{self.token}")
                if resp and resp.startswith("OK:"):
                    print(resp[3:])
                elif resp:
                    print(resp[6:])

            elif ch == '4':
                vehicle = input("Naziv vozila: ")
                resp = self.send(f"VRATI:{vehicle}:{self.token}")
                if resp and resp.startswith("OK:"):
                    print(resp[3:])
                elif resp:
                    print(resp[6:])

            elif ch == '5':
                resp = self.send_auth("MAILBOX")
                if resp and resp.startswith("OK:"):
                    data = resp[3:]
                    if data == "Nema poruka u mailbox-u":
                        print("Mailbox prazan")
                    else:
                        print("\nMAILBOX:")
                        for i, msg in enumerate(data.split('|'), 1):
                            print(f"[{i}] {msg}")
                elif resp:
                    print(resp[6:])

            elif ch == '6':
                resp = self.send_auth("UNREAD")
                if resp and resp.startswith("OK:"):
                    data = resp[3:]
                    if data == "Nema nepročitanih poruka":
                        print("Nema nepročitanih")
                    else:
                        print("\nNEPROČITANE:")
                        for i, msg in enumerate(data.split('|'), 1):
                            print(f"[{i}] {msg}")
                elif resp:
                    print(resp[6:])

            elif ch == '7':
                resp = self.send_auth("CLEAR")
                if resp and resp.startswith("OK:"):
                    print(resp[3:])
                elif resp:
                    print(resp[6:])

            elif ch == '8':
                idx = input("Redni broj: ")
                resp = self.send(f"MARK_READ:{idx}:{self.token}")
                if resp and resp.startswith("OK:"):
                    print(resp[3:])
                elif resp:
                    print(resp[6:])

            elif ch == '0':
                self.send_auth("ODJAVA")
                self.token = None
                print("Odjavljeni")
                break

            else:
                print("Pogrešan izbor")

    def run(self):
        print("\n" + "=" * 40)
        print("   SISTEM ZA IZNAJMLJIVANJE")
        print("=" * 40)

        while True:
            print("\n1. Prijava")
            print("2. Registracija")
            print("3. Izlaz")
            ch = input("Izbor: ")

            if ch == '1':
                self.connect()
                if self.login():
                    self.menu()
                self.sock.close()
            elif ch == '2':
                self.connect()
                self.register()
                self.sock.close()
            elif ch == '3':
                print("Doviđenja!")
                break
            else:
                print("Pogrešan izbor")


if __name__ == "__main__":
    Client().run()